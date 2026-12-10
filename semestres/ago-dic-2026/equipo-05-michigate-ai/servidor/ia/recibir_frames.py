"""
Proyecto: MichiGate AI - Sistema IoT de Control de Acceso Selectivo para Mascotas
Integrantes: Angel Ricardo Hernández Nava, Uriel Sebastián Herrera Hermosillo
Objetivo: Recepción y decodificación de cuadros de video enviados por la cámara ESP32-WROVER vía MQTT.
"""
import os
import time

import cv2
import numpy as np
import paho.mqtt.client as mqtt

BROKER = "192.168.1.11"      # IP de la PC con Mosquitto
PUERTO = 1883
TOPIC_FRAME = "michigate/cam/frame"
ANCHO, ALTO = 320, 240
ESCALA = 2                     # para ver la ventana mas grande
CARPETA = "capturas"

os.makedirs(CARPETA, exist_ok=True)
ultimo_frame = None
contador = 0


def rgb565_a_bgr(datos):
    """Convierte bytes RGB565 (alto-bajo) a una imagen BGR de OpenCV."""
    px = np.frombuffer(datos, dtype=">u2").reshape(ALTO, ANCHO)
    r = ((px >> 11) & 0x1F) << 3
    g = ((px >> 5) & 0x3F) << 2
    b = (px & 0x1F) << 3
    return np.dstack((b, g, r)).astype(np.uint8)


def on_connect(client, userdata, *args):
    print("Conectado al broker, suscrito a", TOPIC_FRAME)
    client.subscribe(TOPIC_FRAME)


def on_message(client, userdata, msg):
    global ultimo_frame, contador
    if len(msg.payload) != ANCHO * ALTO * 2:
        print("Frame con tamano inesperado:", len(msg.payload))
        return
    ultimo_frame = rgb565_a_bgr(msg.payload)
    contador += 1
    print(time.strftime("%H:%M:%S"), "frame", contador, "recibido")


try:
    cliente = mqtt.Client(mqtt.CallbackAPIVersion.VERSION2)   # paho-mqtt 2.x
except AttributeError:
    cliente = mqtt.Client()                                   # paho-mqtt 1.x
cliente.on_connect = on_connect
cliente.on_message = on_message
cliente.connect(BROKER, PUERTO, 60)
cliente.loop_start()

try:
    guardado = False
    while True:
        if ultimo_frame is not None:
            grande = cv2.resize(ultimo_frame, None, fx=ESCALA, fy=ESCALA,
                                interpolation=cv2.INTER_NEAREST)
            cv2.imshow("MichiGate - camara", grande)
            if not guardado:
                cv2.imwrite(os.path.join(CARPETA, "primer_frame.png"), grande)
                print("Guardado capturas/primer_frame.png (evidencia)")
                guardado = True
        tecla = cv2.waitKey(100) & 0xFF
        if tecla == ord("q"):
            break
except KeyboardInterrupt:
    pass
finally:
    cliente.loop_stop()
    cv2.destroyAllWindows()
