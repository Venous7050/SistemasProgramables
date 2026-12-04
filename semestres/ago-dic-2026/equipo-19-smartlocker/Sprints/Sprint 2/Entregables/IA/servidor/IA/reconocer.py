# ============================================
# Proyecto: SmartLocker
# Archivo: reconocer.py
# Objetivo: Comparar el rostro capturado con una referencia y enviar el comando MQTT.
# Equipo: Mora Vazquez Christian Omar (23241074); Muñoz Vázquez Cesar Adrián (23240346); Martínez Barcenas Carlos Enrique (23240394).
# Materia: Sistemas Programables - ISC TecNM León
# Semestre: ago-dic-2026
# ============================================
import os
import time
import requests
import numpy as np
import cv2
import paho.mqtt.client as mqtt

# ========= CONFIG =========
CAM_URL = "http://10.161.232.40/foto_ia"
BROKER = "broker.hivemq.com"
PORT = 1883
TOPIC_CMD = "smartlocker/equipo_7_esp32_6b29c81d/cmd"
TOPIC_ROSTRO = "smartlocker/equipo_7_esp32_6b29c81d/rostro"

WIDTH, HEIGHT = 160, 120
FRAME_BYTES = WIDTH * HEIGHT * 2

BASE = os.path.dirname(os.path.abspath(__file__))
REF_PATH = os.path.join(BASE, "permitidos", "autorizado.jpg")

UMBRAL = 0.29
# ==========================


def rgb565_a_bgr(data: bytes):
    if len(data) != FRAME_BYTES:
        raise ValueError(f"Bytes inesperados: {len(data)}")
    arr = np.frombuffer(data, dtype=np.uint8).reshape(HEIGHT, WIDTH, 2)
    hi = arr[:, :, 0].astype(np.uint16)
    lo = arr[:, :, 1].astype(np.uint16)
    rgb565 = (hi << 8) | lo
    r8 = ((rgb565 >> 11) & 0x1F) << 3
    g8 = ((rgb565 >> 5) & 0x3F) << 2
    b8 = (rgb565 & 0x1F) << 3
    bgr = np.zeros((HEIGHT, WIDTH, 3), dtype=np.uint8)
    bgr[:, :, 0] = b8
    bgr[:, :, 1] = g8
    bgr[:, :, 2] = r8
    return bgr


def descargar_foto_cam(intentos=3, timeout=10):
    for i in range(intentos):
        try:
            print(f"  Descargando foto (intento {i+1}/{intentos})...")
            r = requests.get(CAM_URL, timeout=timeout)
            if r.status_code != 200:
                print("  HTTP", r.status_code, "- reintento...")
                time.sleep(1)
                continue
            if len(r.content) != FRAME_BYTES:
                print("  Tamaño raro:", len(r.content), "- reintento...")
                time.sleep(1)
                continue
            return rgb565_a_bgr(r.content)
        except requests.exceptions.RequestException as e:
            print("  Error de red:", type(e).__name__, "- reintento...")
            time.sleep(1.5)
    return None


def detectar_cara(img_bgr, cascade):
    grande = cv2.resize(img_bgr, (0, 0), fx=4, fy=4, interpolation=cv2.INTER_LINEAR)
    gris = cv2.cvtColor(grande, cv2.COLOR_BGR2GRAY)
    gris = cv2.equalizeHist(gris)
    caras = cascade.detectMultiScale(
        gris,
        scaleFactor=1.05,
        minNeighbors=3,
        minSize=(20, 20),
    )
    if len(caras) == 0:
        return None
    x, y, w, h = max(caras, key=lambda c: c[2] * c[3])
    return gris[y : y + h, x : x + w]


def similitud(cara_a, cara_b):
    a = cv2.resize(cara_a, (64, 64))
    b = cv2.resize(cara_b, (64, 64))
    ha = cv2.calcHist([a], [0], None, [64], [0, 256])
    hb = cv2.calcHist([b], [0], None, [64], [0, 256])
    cv2.normalize(ha, ha)
    cv2.normalize(hb, hb)
    return float(cv2.compareHist(ha, hb, cv2.HISTCMP_CORREL))


def publicar_abrir():
    c = mqtt.Client()
    c.connect(BROKER, PORT, 60)
    c.loop_start()
    time.sleep(0.3)
    info = c.publish(TOPIC_CMD, "1", qos=0)
    time.sleep(0.5)
    c.loop_stop()
    c.disconnect()
    print(">>> MQTT: abrir (cmd=1) enviado")


def main():
    if not os.path.isfile(REF_PATH):
        print("No encuentro la foto de referencia:")
        print(REF_PATH)
        print("Pon autorizado.jpg en la carpeta permitidos")
        return

    cascade = cv2.CascadeClassifier(
        cv2.data.haarcascades + "haarcascade_frontalface_default.xml"
    )
    ref = cv2.imread(REF_PATH)
    if ref is None:
        print("No pude leer autorizado.jpg")
        return
    cara_ref = detectar_cara(ref, cascade)
    if cara_ref is None:
        print("En autorizado.jpg no detecté cara. Usa otra foto de frente.")
        return
    print("Referencia OK:", REF_PATH)

    print("Esperando modo rostro (pulsa A en el pad)...")
    print("Ctrl+C para salir")

    cliente = mqtt.Client()
    estado = {"activo": False}

    def on_message(client, userdata, msg):
        m = msg.payload.decode().strip()
        print("MQTT rostro:", m)
        if m == "1":
            estado["activo"] = True
        elif m == "0":
            estado["activo"] = False

    cliente.on_message = on_message
    cliente.connect(BROKER, PORT, 60)
    cliente.subscribe(TOPIC_ROSTRO)
    cliente.loop_start()

    try:
        while True:
            if not estado["activo"]:
                time.sleep(0.2)
                continue

            print("Modo rostro activo → pidiendo foto a la CAM...")
            time.sleep(1.5)
            img = descargar_foto_cam()
            if img is None:
                print("Sin foto en /foto_ia. ¿Salió 'Foto IA lista' en la CAM?")
                estado["activo"] = False
                continue

            cara = detectar_cara(img, cascade)

            # SIN CARA: solo consola, sin ventana (no se traba)
            if cara is None:
                print(">>> SIN CARA: no se detectó rostro en la foto de la CAM")
                print("    Acércate, más luz de frente, y pulsa A de nuevo.")
                estado["activo"] = False
                continue

            score = similitud(cara_ref, cara)
            print(f"Similitud: {score:.3f} (umbral {UMBRAL})")

            if score >= UMBRAL:
                print(">>> PERSONA PERMITIDA → enviando abrir")
                publicar_abrir()
            else:
                print(">>> NO autorizado (cara detectada pero no coincide)")

            estado["activo"] = False
            print("Esperando otra vez la tecla A...")

    except KeyboardInterrupt:
        print("Salir")
    finally:
        cliente.loop_stop()
        cliente.disconnect()


if __name__ == "__main__":
    main()