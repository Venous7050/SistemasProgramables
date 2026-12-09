# ==============================================================================
# Proyecto:    MasaViva - Incubadora inteligente de masa madre con IoT e IA
# Archivo:     Servidor/servidor_ia.py
# Objetivo:    Servidor que corre en la computadora. Escucha los sensores por
#              MQTT, entrena el modelo de IA con cada lectura, publica la
#              predicción para la interfaz web, la guarda en Firebase y, cuando
#              la IA detecta que la masa ya casi está o ya está lista, manda la
#              orden al ESP32 para activar el buzzer y los LEDs
#              (Sensor -> IA -> Actuador).
# Integrantes: Juan Pablo Mateo Vázquez Ortega       No. control: 23240446
#              Diego Alejandro Morales Vega          No. control: 22240344
#              Christopher Leonardo Troncoso Ponce   No. control: 23240378
# Materia:     Sistemas Programables - Instituto Tecnológico de León
# Grupo:       7D            Maestra: Tapia Ibarra Ma Verónica
# Fecha:       Diciembre 2026
#
# Uso:   python servidor_ia.py          (modo normal, masa real)
#        python servidor_ia.py --demo   (modo demo para el video)
# ==============================================================================
import argparse
import json
import re
import threading
import time
from datetime import datetime

import paho.mqtt.client as mqtt
import requests

import config_servidor as cfg
from modelo_ia import PredictorFermentacion


class ServidorIA:

    def __init__(self, demo=False):
        self.demo = demo
        params = cfg.DEMO if demo else cfg.NORMAL
        self.predictor = PredictorFermentacion(**params)
        self.predecir_cada_s = params["predecir_cada_s"]
        self.ultima_temp = None
        self.ultimo_estado = None
        self.ultimo_firebase = 0
        self.candado = threading.Lock()

        self.cliente = mqtt.Client(mqtt.CallbackAPIVersion.VERSION2,
                                   client_id="masaviva-servidor-ia-{}".format(int(time.time())))
        self.cliente.on_connect = self.al_conectar
        self.cliente.on_message = self.al_recibir

    # ------------------------------------------------------------------
    # Firebase
    # ------------------------------------------------------------------
    def cargar_historial(self):
        """Carga las últimas horas del historial para que la IA no empiece en cero."""
        if self.demo:
            print("Modo demo: no se carga historial")
            return
        try:
            url = cfg.FIREBASE_URL + '/masaviva/historial.json?orderBy="$key"&limitToLast=500'
            datos = requests.get(url, timeout=10).json() or {}
            limite = time.time() - cfg.HORAS_HISTORIAL * 3600
            puntos = []
            for r in datos.values():
                try:
                    t = datetime.strptime(r["fecha_hora"], "%Y-%m-%d %H:%M:%S").timestamp()
                except (KeyError, ValueError, TypeError):
                    continue
                if t >= limite and r.get("distancia_cm", -1) > 0:
                    temp = r.get("temperatura_c")
                    puntos.append((t, r.get("crecimiento_pct", 0), temp if temp and temp >= 0 else None))
            for t, pct, temp in sorted(puntos):
                self.predictor.agregar(t, pct, temp, forzar=True)
            print("Historial de Firebase cargado: {} puntos".format(len(self.predictor.puntos)))
        except Exception as e:
            print("No se pudo leer el historial de Firebase:", e)

    def guardar_prediccion(self, pred):
        """PUT = predicción actual, POST = historial de predicciones."""
        try:
            requests.put(cfg.FIREBASE_URL + "/masaviva/ia/prediccion_actual.json", json=pred, timeout=10)
            requests.post(cfg.FIREBASE_URL + "/masaviva/ia/historial.json", json=pred, timeout=10)
        except Exception as e:
            print("Error guardando predicción en Firebase:", e)

    # ------------------------------------------------------------------
    # MQTT
    # ------------------------------------------------------------------
    def al_conectar(self, cliente, userdata, flags, reason_code, properties=None):
        print("Conectado al bróker MQTT ({})".format(reason_code))
        cliente.subscribe([(cfg.TOPIC_CRECIMIENTO, 0), (cfg.TOPIC_TEMP, 0), (cfg.TOPIC_REINICIAR, 0)])

    def al_recibir(self, cliente, userdata, msg):
        texto = msg.payload.decode("utf-8", errors="ignore").strip()
        with self.candado:
            if msg.topic == cfg.TOPIC_TEMP:
                try:
                    self.ultima_temp = float(texto)
                except ValueError:
                    self.ultima_temp = None

            elif msg.topic == cfg.TOPIC_REINICIAR:
                self.predictor.reiniciar()
                self.ultimo_estado = None
                print("Masa alimentada: el modelo empieza de cero")

            elif msg.topic == cfg.TOPIC_CRECIMIENTO:
                # Llega "45% (12.0 cm)" o "Sin lectura"
                coincide = re.match(r"(\d+)%", texto)
                if coincide:
                    self.predictor.agregar(time.time(), int(coincide.group(1)), self.ultima_temp)

    # ------------------------------------------------------------------
    # Ciclo de predicción: Sensor -> IA -> Actuador
    # ------------------------------------------------------------------
    def ciclo_prediccion(self):
        while True:
            time.sleep(self.predecir_cada_s)
            with self.candado:
                pred = self.predictor.predecir()
            estado = pred["estado"]

            # 1) Mandar la predicción a la interfaz web
            self.cliente.publish(cfg.TOPIC_PREDICCION, json.dumps(pred))
            print("[{}] {} | n={} | vel={} %/h | R²={} | {}".format(
                datetime.now().strftime("%H:%M:%S"), estado, pred["n"],
                pred.get("velocidad_pct_h", "-"), pred.get("r2", "-"), pred.get("mensaje", "")))

            # 2) Si cambió a PRONTO o LISTA -> orden al actuador (solo una vez por cambio)
            if estado != self.ultimo_estado and estado in ("PRONTO", "LISTA", "FERMENTANDO"):
                orden = "NORMAL" if estado == "FERMENTANDO" else estado
                self.cliente.publish(cfg.TOPIC_ORDEN_IA, orden)
                print("Orden al ESP32 ->", orden)
            if estado != "SIN_DATOS":
                self.ultimo_estado = estado

            # 3) Guardar en Firebase cada minuto
            if time.time() - self.ultimo_firebase >= cfg.INTERVALO_FIREBASE_S and estado != "SIN_DATOS":
                self.ultimo_firebase = time.time()
                self.guardar_prediccion(pred)

    # ------------------------------------------------------------------
    def iniciar(self):
        print("=" * 60)
        print(" MasaViva - Servidor de IA ({})".format("DEMO" if self.demo else "normal"))
        print("=" * 60)
        self.cargar_historial()
        self.cliente.connect(cfg.MQTT_BROKER, cfg.MQTT_PORT, keepalive=60)
        threading.Thread(target=self.ciclo_prediccion, daemon=True).start()
        try:
            self.cliente.loop_forever()
        except KeyboardInterrupt:
            print("\nServidor detenido")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Servidor de IA de MasaViva")
    parser.add_argument("--demo", action="store_true",
                        help="Modo demo: predicciones en segundos para el video")
    args = parser.parse_args()
    ServidorIA(demo=args.demo).iniciar()
