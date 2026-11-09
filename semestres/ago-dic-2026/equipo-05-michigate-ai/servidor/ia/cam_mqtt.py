# MichiGate AI - Sprint 2
# Freenove ESP32-WROVER (firmware CON camara): publica fotogramas por MQTT.
# Formato: RGB565 crudo, 320x240 (153600 bytes), bytes en orden alto-bajo.
# Guardalo en la placa como main.py (o ejecutalo con Run desde Thonny).

import network
import time
import gc
import ubinascii
import machine
from umqtt.simple import MQTTClient
from camera import Camera, FrameSize, PixelFormat

# ---------- Configuracion ----------
SSID = "iPhone de Uriel"
PASSWORD = "slipy777"
BROKER = "172.20.10.14"          # IP de la PC con Mosquitto
TOPIC_FRAME = b"michigate/cam/frame"
CLIENT_ID = b"michigate-cam-" + ubinascii.hexlify(machine.unique_id())
INTERVALO_S = 1                    # segundos entre fotogramas

cam = Camera(
    frame_size=FrameSize.QVGA,     # 320x240 (si falla la memoria, vuelve a QQVGA)
    pixel_format=PixelFormat.RGB565,
    xclk_freq=20000000,
    init=True,
)


def wifi():
    sta = network.WLAN(network.STA_IF)
    sta.active(False)
    time.sleep(1)
    sta.active(True)
    time.sleep(1)
    sta.connect(SSID, PASSWORD)
    intentos = 0
    while not sta.isconnected():
        time.sleep(0.5)
        intentos += 1
        if intentos > 40:
            machine.reset()
    print("WiFi OK", sta.ifconfig()[0])


def mqtt():
    c = MQTTClient(CLIENT_ID, BROKER, keepalive=60)
    c.connect()
    print("MQTT OK")
    return c


wifi()
client = mqtt()
n = 0

while True:
    try:
        frame = cam.capture()
        if frame:
            client.publish(TOPIC_FRAME, frame)
            n += 1
            print("frame", n, len(frame), "bytes")
        gc.collect()
        time.sleep(INTERVALO_S)
    except OSError as e:
        print("Error MQTT/red:", e)
        time.sleep(2)
        try:
            client = mqtt()
        except OSError:
            pass
