# ============================================
# Proyecto: SmartLocker
# Archivo: mqtt_cliente.py
# Objetivo: Conectar el ESP32 a Wi-Fi y gestionar publicación/suscripción MQTT.
# Equipo: Mora Vazquez Christian Omar (23241074); Muñoz Vázquez Cesar Adrián (23240346); Martínez Barcenas Carlos Enrique (23240394).
# Materia: Sistemas Programables - ISC TecNM León
# Semestre: ago-dic-2026
# ============================================
# ============================================================
# mqtt_cliente
# ============================================================

import network
import machine
import ubinascii
from time import sleep, ticks_ms, ticks_diff
from umqtt.simple import MQTTClient
import configuracion


class MqttCliente:
    def __init__(self, callback_cmd=None):
        self.client = None
        self.callback_cmd = callback_cmd
        self.ultimo_intento = ticks_ms()

    def conectar_wifi(self):
        sta = network.WLAN(network.STA_IF)
        sta.active(True)

        if sta.isconnected():
            print("Wi-Fi OK. IP:", sta.ifconfig()[0])
            return True

        for ssid, password in configuracion.WIFI_REDES:
            if not ssid:
                continue
            print("Conectando a:", ssid)
            try:
                sta.disconnect()
            except Exception:
                pass
            try:
                sta.connect(ssid, password if password else "")
            except Exception as e:
                print("Error WiFi:", e)
                continue

            inicio = ticks_ms()
            while not sta.isconnected():
                if ticks_diff(ticks_ms(), inicio) >= configuracion.TIEMPO_ESPERA_WIFI_S * 1000:
                    print("Timeout:", ssid)
                    break
                sleep(0.25)

            if sta.isconnected():
                print("Wi-Fi OK. IP:", sta.ifconfig()[0])
                return True

        raise OSError("Sin Wi-Fi")

    def _on_message(self, topic, msg):
        t = topic.decode() if isinstance(topic, bytes) else str(topic)
        m = msg.decode() if isinstance(msg, bytes) else str(msg)
        m = m.strip()
        print("MQTT:", t, "->", m)
        if t.endswith("/cmd") and self.callback_cmd:
            self.callback_cmd(m)

    def conectar(self):
        self.ultimo_intento = ticks_ms()
        self.conectar_wifi()

        cid = b"sl7-" + ubinascii.hexlify(machine.unique_id())
        cliente = MQTTClient(
            cid,
            configuracion.BROKER,
            port=configuracion.PUERTO,
            keepalive=60,
        )
        cliente.set_callback(self._on_message)
        cliente.connect()
        cliente.subscribe(configuracion.TOPIC_CMD)
        self.client = cliente
        self.ultimo_intento = ticks_ms()
        print("MQTT OK:", configuracion.BROKER)
        print("Suscrito:", configuracion.TOPIC_CMD.decode())
        return True

    def publicar(self, topic, valor, retain=False):
        if self.client is None:
            return
        try:
            if not isinstance(topic, bytes):
                topic = str(topic).encode()
            if not isinstance(valor, bytes):
                valor = str(valor).encode()
            self.client.publish(topic, valor, retain=retain)
        except Exception as e:
            print("Error publish:", e)
            try:
                self.client.disconnect()
            except Exception:
                pass
            self.client = None
            self.ultimo_intento = ticks_ms()

    def check(self):
        if self.client is not None:
            try:
                self.client.check_msg()
                return
            except Exception as e:
                print("MQTT perdido:", e)
                try:
                    self.client.disconnect()
                except Exception:
                    pass
                self.client = None
                self.ultimo_intento = ticks_ms()
                return

        if ticks_diff(ticks_ms(), self.ultimo_intento) >= configuracion.INTERVALO_REINTENTO_MQTT_MS:
            try:
                self.conectar()
            except Exception as e:
                print("Reintento MQTT:", e)