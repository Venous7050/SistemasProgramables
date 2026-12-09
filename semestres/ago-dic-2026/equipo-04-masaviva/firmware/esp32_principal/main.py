# ==============================================================================
# Proyecto:    MasaViva - Incubadora inteligente de masa madre con IoT e IA
# Archivo:     HAL/esp32_principal/main.py
# Objetivo:    Lógica principal del ESP32: lee los sensores a través de la HAL,
#              controla la temperatura de la incubadora (24-28 °C), publica todo
#              por MQTT, guarda el historial en Firebase y obedece las órdenes
#              que llegan del celular, de la página web y del servidor de IA.
#              También maneja el foco del modo observación (se prende 3 min,
#              pide una foto y mientras está prendido no cuenta la tapa).
# Integrantes: Juan Pablo Mateo Vázquez Ortega       No. control: 23240446
#              Diego Alejandro Morales Vega          No. control: 22240344
#              Christopher Leonardo Troncoso Ponce   No. control: 23240378
# Materia:     Sistemas Programables - Instituto Tecnológico de León
# Grupo:       7D            Maestra: Tapia Ibarra Ma Verónica
# Fecha:       Diciembre 2026
# ==============================================================================
import machine
import network
import time
import ubinascii
import ujson
import urequests
import ntptime
import gc
from umqtt.simple import MQTTClient

import config as cfg
import hal

# ------------------------------------------------------------------------------
# 1. Crear los objetos de la HAL (aquí se "conecta" el hardware)
# ------------------------------------------------------------------------------
hal.desactivar_brownout()

dht11      = hal.SensorDHT11(cfg.PIN_DHT)
luz        = hal.SensorLuz(cfg.PIN_LDR)
ultrasonico = hal.SensorUltrasonico(cfg.PIN_TRIG, cfg.PIN_ECHO)
calefactor = hal.Rele(cfg.PIN_RELE, cfg.RELE_ACTIVO_EN_BAJO)
foco       = hal.Foco(cfg.PIN_FOCO, cfg.RELE_ACTIVO_EN_BAJO)
leds       = hal.Semaforo(cfg.PIN_LED_VERDE, cfg.PIN_LED_AMARILLO, cfg.PIN_LED_ROJO)
buzzer     = hal.Buzzer(cfg.PIN_BUZZER)

CLIENT_ID = b"masaviva_" + ubinascii.hexlify(machine.unique_id())

modo_rele = "AUTO"          # AUTO / ON / OFF (lo cambia el celular o la web)
client = None               # cliente MQTT (se usa dentro del callback)
foto_pendiente_en = None    # ticks_ms en que hay que pedir la foto (modo observación)


# ------------------------------------------------------------------------------
# 2. Utilidades
# ------------------------------------------------------------------------------
def fecha_hora():
    """Fecha y hora de México (UTC-6) en formato YYYY-MM-DD HH:MM:SS."""
    t = time.localtime(time.time() - 6 * 3600)
    return "{:04d}-{:02d}-{:02d} {:02d}:{:02d}:{:02d}".format(t[0], t[1], t[2], t[3], t[4], t[5])


def publicar(topico, texto):
    if client:
        try:
            client.publish(topico, texto)
        except Exception as e:
            print("No se pudo publicar:", e)


# ------------------------------------------------------------------------------
# 3. Firebase (API REST)
# ------------------------------------------------------------------------------
def guardar_en_firebase(registro):
    gc.collect()                                   # liberar RAM antes del HTTPS
    datos = ujson.dumps(registro)
    try:
        # PUT = sobrescribe el estado actual | POST = agrega al historial con ID único
        r1 = urequests.put(cfg.FIREBASE_URL + "/masaviva/estado_actual.json", data=datos)
        r1.close()
        r2 = urequests.post(cfg.FIREBASE_URL + "/masaviva/historial.json", data=datos)
        r2.close()
        print("Firebase ->", registro["fecha_hora"], "| Temp:", registro["temperatura_c"],
              "| Masa:", registro["crecimiento_pct"], "%")
    except Exception as e:
        print("Error al guardar en Firebase:", e)
    finally:
        gc.collect()


# ------------------------------------------------------------------------------
# 4. Wi-Fi y MQTT
# ------------------------------------------------------------------------------
def conectar_wifi():
    wlan = network.WLAN(network.STA_IF)
    wlan.active(True)
    if not wlan.isconnected():
        print("Conectando a Wi-Fi '{}'...".format(cfg.WIFI_SSID), end="")
        wlan.connect(cfg.WIFI_SSID, cfg.WIFI_PASS)
        intentos = 0
        while not wlan.isconnected() and intentos < 30:
            print(".", end="")
            time.sleep(0.5)
            intentos += 1
    if wlan.isconnected():
        print("\nWi-Fi conectado, IP:", wlan.ifconfig()[0])
        try:
            ntptime.settime()                      # hora real para los registros
            print("Hora sincronizada:", fecha_hora())
        except Exception:
            print("No se pudo sincronizar la hora (NTP)")
        return True
    print("\nNo se pudo conectar al Wi-Fi")
    return False


def estado_foco():
    """Texto que espera la interfaz: "ON (175 s)" u "OFF"."""
    if foco.encendido:
        return "ON ({} s)".format(foco.segundos_restantes())
    return "OFF"


def al_recibir_mqtt(topico, mensaje):
    """Callback: llega una orden por MQTT."""
    global modo_rele, foto_pendiente_en
    msg = mensaje.decode("utf-8").strip().upper()
    print("Mensaje:", topico.decode(), "->", msg)

    if topico == cfg.TOPIC_SUB_RELE:
        if msg in ("ON", "1"):
            modo_rele = "ON"
            calefactor.encender()
        elif msg in ("OFF", "0"):
            modo_rele = "OFF"
            calefactor.apagar()
        else:
            modo_rele = "AUTO"

    elif topico == cfg.TOPIC_SUB_BUZZER:
        if msg in ("ON", "1"):
            buzzer.sonar(1800, 300)
        else:
            buzzer.callar()

    elif topico == cfg.TOPIC_SUB_FOCO:
        # Modo observación: foco prendido 3 min y una foto con buena luz
        if msg in ("ON", "1"):
            foco.encender_por(cfg.FOCO_DURACION_S)
            foto_pendiente_en = time.ticks_add(time.ticks_ms(), cfg.FOCO_ESPERA_FOTO_MS)
            publicar(cfg.TOPIC_PUB_ACCION, "Foco prendido: modo observacion 3 min")
        else:
            foco.apagar()
            foto_pendiente_en = None
            publicar(cfg.TOPIC_PUB_ACCION, "Foco apagado")
        publicar(cfg.TOPIC_PUB_FOCO, estado_foco())

    elif topico == cfg.TOPIC_SUB_IA:
        # Orden que manda el servidor de IA según su predicción
        # (aquí se cierra el ciclo Sensor -> IA -> Actuador)
        if msg == "LISTA":
            buzzer.melodia_lista()
            leds.parpadear(leds.verde, veces=5)
            publicar(cfg.TOPIC_PUB_ACCION, "IA: masa lista -> buzzer + LED verde")
        elif msg == "PRONTO":
            buzzer.aviso_pronto()
            leds.parpadear(leds.amarillo, veces=3)
            publicar(cfg.TOPIC_PUB_ACCION, "IA: falta poco -> aviso + LED amarillo")
        else:
            publicar(cfg.TOPIC_PUB_ACCION, "IA: fermentando normal")


def conectar_mqtt():
    c = MQTTClient(CLIENT_ID, cfg.MQTT_BROKER, port=cfg.MQTT_PORT, keepalive=60)
    c.set_callback(al_recibir_mqtt)
    c.connect()
    c.subscribe(cfg.TOPIC_SUB_RELE)
    c.subscribe(cfg.TOPIC_SUB_BUZZER)
    c.subscribe(cfg.TOPIC_SUB_IA)
    c.subscribe(cfg.TOPIC_SUB_FOCO)
    print("Conectado a MQTT y suscrito a los controles")
    return c


# ------------------------------------------------------------------------------
# 5. Lógica de control de la incubadora
# ------------------------------------------------------------------------------
def calcular_crecimiento(distancia_cm):
    """Convierte la distancia del ultrasónico a % de crecimiento (0 % recién
    alimentada, 100 % cuando ya dobló su altura)."""
    if distancia_cm is None:
        return 0, False, "Sin lectura"
    rango = cfg.DISTANCIA_FRASCO_VACIO - cfg.DISTANCIA_MASA_LISTA
    avance = cfg.DISTANCIA_FRASCO_VACIO - distancia_cm
    pct = int(max(0, min(100, (avance / rango) * 100)))
    lista = distancia_cm <= cfg.DISTANCIA_MASA_LISTA
    return pct, lista, "{}% ({} cm)".format(pct, distancia_cm)


def decidir(temp, tapa_abierta, masa_lista):
    """Decide calefactor, LEDs y buzzer. Regresa el texto de estado."""
    if temp is None:
        calefactor.apagar()                        # seguridad: sin DHT11 no se calienta
        leds.poner(False, False, True)
        return "SIN LECTURA DHT11"

    if temp > cfg.TEMP_MAX:
        calefactor.apagar()                        # seguridad: se apaga aunque esté en ON
        leds.poner(False, False, True)
        buzzer.sonar(2500, 150)
        return "EXCESO DE TEMP (>28C)"

    if tapa_abierta:
        if modo_rele == "AUTO":
            calefactor.apagar()
        leds.poner(False, False, True)
        buzzer.sonar(2000, 80)
        return "ALERTA: TAPA ABIERTA"

    if masa_lista:
        if modo_rele == "AUTO":
            calefactor.apagar()
        leds.poner(True, False, False)
        buzzer.sonar(1500, 150)
        return "MASA LISTA PARA HORNEAR"

    if temp < cfg.TEMP_MIN:
        if modo_rele == "AUTO":
            calefactor.encender()
        leds.poner(False, True, False)
        return "CALENTANDO (<24C)"

    # 24-28 °C: rango óptimo. Histéresis: si venía calentando sigue hasta 26 °C
    if modo_rele == "AUTO":
        calefactor.poner(calefactor.encendido and temp < cfg.TEMP_APAGAR)
    leds.poner(True, False, False)
    return "FERMENTACION OPTIMA (24-28C)"


# ------------------------------------------------------------------------------
# 6. Programa principal
# ------------------------------------------------------------------------------
def autoprueba():
    calefactor.apagar()
    foco.apagar()
    for estado in ((True, False, False), (False, True, False), (False, False, True)):
        leds.poner(*estado)
        time.sleep(0.3)
    buzzer.sonar(1800, 120)
    leds.poner(False, False, False)


def main():
    global client, foto_pendiente_en
    autoprueba()
    conectar_wifi()
    try:
        client = conectar_mqtt()
    except Exception as e:
        print("Error conectando a MQTT:", e)

    ultimo_mqtt = time.ticks_ms()
    ultimo_firebase = time.ticks_ms()
    temp, hum = None, None

    print("\nMasaViva en ejecución (MQTT cada 3 s | Firebase cada 15 s)\n")

    while True:
        try:
            if client:
                client.check_msg()                 # revisar órdenes sin bloquear

            ahora = time.ticks_ms()

            # --- Foco: apagado automático a los 3 min y foto pendiente ---
            if foco.revisar():
                publicar(cfg.TOPIC_PUB_FOCO, "OFF")
                publicar(cfg.TOPIC_PUB_ACCION, "Foco apagado solo (3 min)")
            if foto_pendiente_en is not None and time.ticks_diff(ahora, foto_pendiente_en) >= 0:
                foto_pendiente_en = None
                publicar(cfg.TOPIC_PUB_CAM_TOMAR, "foto")   # la cámara la toma con el foco prendido

            if time.ticks_diff(ahora, ultimo_mqtt) >= cfg.INTERVALO_MQTT_MS:
                ultimo_mqtt = ahora

                # --- Leer sensores (todo por la HAL) ---
                luz_pct = luz.porcentaje()
                t, h = dht11.leer()
                if t is not None:
                    temp, hum = t, h
                distancia = ultrasonico.distancia_cm(cfg.MUESTRAS_ULTRASONICO)
                # Con el foco prendido el LDR ve mucha luz aunque la tapa esté
                # cerrada, así que en modo observación no se revisa la tapa
                if foco.encendido:
                    tapa_abierta = False
                    str_tapa = "MODO OBSERVACION"
                else:
                    tapa_abierta = luz_pct >= cfg.UMBRAL_TAPA_LUZ
                    str_tapa = "ABIERTA" if tapa_abierta else "CERRADA"
                crec_pct, masa_lista, str_crec = calcular_crecimiento(distancia)

                # --- Decidir y actuar ---
                estado = decidir(temp, tapa_abierta, masa_lista)
                str_rele = "{} ({})".format("ON" if calefactor.encendido else "OFF", modo_rele)

                print("Temp:", temp, "| Hum:", hum, "| Luz:", luz_pct, "% (" + str_tapa + ")",
                      "| Masa:", str_crec, "| Relé:", str_rele, "| Foco:", estado_foco(), "|", estado)

                # --- Publicar por MQTT ---
                publicar(cfg.TOPIC_PUB_DHT, "{} C | {} %".format(temp, hum))
                publicar(cfg.TOPIC_PUB_TEMP, str(temp))
                publicar(cfg.TOPIC_PUB_HUM, str(hum))
                publicar(cfg.TOPIC_PUB_LUZ, "{}%".format(luz_pct))
                publicar(cfg.TOPIC_PUB_TAPA, str_tapa)
                publicar(cfg.TOPIC_PUB_CRECIMIENTO, str_crec)
                publicar(cfg.TOPIC_PUB_ESTADO, estado)
                publicar(cfg.TOPIC_PUB_RELE, str_rele)
                publicar(cfg.TOPIC_PUB_FOCO, estado_foco())

                # --- Guardar en Firebase cada 15 s ---
                if time.ticks_diff(ahora, ultimo_firebase) >= cfg.INTERVALO_FIREBASE_MS:
                    ultimo_firebase = ahora
                    guardar_en_firebase({
                        "fecha_hora": fecha_hora(),
                        "temperatura_c": temp if temp is not None else -1,
                        "humedad_pct": hum if hum is not None else -1,
                        "luz_pct": luz_pct,
                        "tapa": str_tapa,
                        "distancia_cm": distancia if distancia is not None else -1,
                        "crecimiento_pct": crec_pct,
                        "calefactor_rele": "ON" if calefactor.encendido else "OFF",
                        "modo_rele": modo_rele,
                        "foco": "ON" if foco.encendido else "OFF",
                        "estado": estado,
                    })

            time.sleep_ms(50)

        except Exception as e:
            print("Reconectando...", e)
            time.sleep(2)
            try:
                conectar_wifi()
                client = conectar_mqtt()
            except Exception:
                pass


main()
