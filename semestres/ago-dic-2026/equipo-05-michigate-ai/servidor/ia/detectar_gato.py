# MichiGate AI - Sprint 2 (servidor + IA)  -  version 2.1
# camara (MQTT) -> YOLO detecta gato -> valida RFID -> actuadores -> Firebase
#   * Gato + etiqueta RFID autorizada reciente  -> LED verde + servo abre  ("autorizado")
#   * Gato sin etiqueta autorizada              -> LED rojo + buzzer corto ("denegado")
#   * Sin gato por unos segundos                -> servo cierra, LED apagado
# Cada decision se guarda en Firestore (coleccion "accesos") si existe firebase-key.json.
# Salir: tecla q en la ventana, o Ctrl+C.
import os
import time

import cv2
import numpy as np
import paho.mqtt.client as mqtt
from ultralytics import YOLO

# ---------- Configuracion ----------
BROKER = "127.0.0.1"           # Mosquitto corre en esta misma PC
PUERTO = 1883
TOPIC_FRAME = "michigate/cam/frame"
TOPIC_RFID = "michigate/rfid"
TOPIC_LED = "michigate/led/cmd"
TOPIC_SERVO = "michigate/servo/cmd"
TOPIC_BUZZER = "michigate/buzzer/cmd"

ANCHO, ALTO = 320, 240
CLASE_GATO = 15                # indice de "cat" en COCO
CONFIANZA = 0.40
SEGUNDOS_SIN_GATO = 3          # sin gato este tiempo -> cerrar y apagar
VENTANA_RFID = 10              # una lectura RFID vale este numero de segundos
AUTORIZADOS = {"0978153A", "89DAD3E6"}  # UIDs autorizados

CARPETA = "capturas"
LOG = "log_decisiones.txt"
CLAVE_FIREBASE = "firebase-key.json"

os.makedirs(CARPETA, exist_ok=True)

# ---------- Firebase (opcional) ----------
db = None
SERVER_TS = None
if os.path.exists(CLAVE_FIREBASE):
    try:
        import firebase_admin
        from firebase_admin import credentials, firestore
        firebase_admin.initialize_app(credentials.Certificate(CLAVE_FIREBASE))
        db = firestore.client()
        SERVER_TS = firestore.SERVER_TIMESTAMP
        print("Firebase conectado")
    except Exception as e:
        print("Firebase no disponible:", e)
else:
    print("Sin", CLAVE_FIREBASE, "- no se registrara en Firebase")


def registrar(texto):
    linea = time.strftime("%Y-%m-%d %H:%M:%S") + "  " + texto
    print(linea)
    with open(LOG, "a", encoding="utf-8") as f:
        f.write(linea + "\n")


def subir_firebase(gato_id, estado):
    if db is None:
        return
    try:
        db.collection("accesos").add(
            {"fecha_hora": SERVER_TS, "gato_id": gato_id, "estado": estado})
        registrar("Firebase: accesos <- gato_id=%s estado=%s" % (gato_id, estado))
    except Exception as e:
        registrar("Error al subir a Firebase: %s" % e)


# ---------- Estado compartido con MQTT ----------
modelo = YOLO("yolov8n.pt")
ultimo_frame = None
frame_nuevo = False
contador = 0
ultimo_uid = None
t_uid = 0


def rgb565_a_bgr(datos):
    px = np.frombuffer(datos, dtype=">u2").reshape(ALTO, ANCHO)
    r = ((px >> 11) & 0x1F) << 3
    g = ((px >> 5) & 0x3F) << 2
    b = (px & 0x1F) << 3
    return np.dstack((b, g, r)).astype(np.uint8)


def gray_a_bgr(datos):
    gray = np.frombuffer(datos, dtype=np.uint8).reshape(ALTO, ANCHO)
    return cv2.cvtColor(gray, cv2.COLOR_GRAY2BGR)


def on_connect(client, userdata, *args):
    registrar("Conectado al broker (frames y RFID)")
    client.subscribe(TOPIC_FRAME)
    client.subscribe(TOPIC_RFID)


def on_message(client, userdata, msg):
    global ultimo_frame, frame_nuevo, contador, ultimo_uid, t_uid
    if msg.topic == TOPIC_RFID:
        ultimo_uid = msg.payload.decode(errors="ignore").strip().upper()
        t_uid = time.time()
        print("RFID leido:", ultimo_uid)
        return

    tam = len(msg.payload)
    if tam == ANCHO * ALTO:
        ultimo_frame = gray_a_bgr(msg.payload)
    elif tam == ANCHO * ALTO * 2:
        ultimo_frame = rgb565_a_bgr(msg.payload)
    else:
        print("Frame con tamano inesperado:", tam)
        return

    frame_nuevo = True
    contador += 1


try:
    cliente = mqtt.Client(mqtt.CallbackAPIVersion.VERSION2)   # paho-mqtt 2.x
except AttributeError:
    cliente = mqtt.Client()                                   # paho-mqtt 1.x
cliente.on_connect = on_connect
cliente.on_message = on_message
cliente.connect(BROKER, PUERTO, 60)
cliente.loop_start()


def uid_valido():
    """UID leido hace poco, o None."""
    if ultimo_uid and time.time() - t_uid <= VENTANA_RFID:
        return ultimo_uid
    return None


def aplicar(estado, uid, conf):
    if estado == "autorizado":
        registrar("GATO (conf %.2f) + RFID %s -> AUTORIZADO: LED verde, servo abre" % (conf, uid))
        cliente.publish(TOPIC_LED, "verde")
        cliente.publish(TOPIC_SERVO, "abrir")
        cliente.publish("michigate/ia/decision", "Gato autorizado (%.0f%%)" % (conf * 100))
    else:
        registrar("GATO (conf %.2f) sin RFID autorizado (%s) -> DENEGADO: LED rojo, buzzer" % (conf, uid))
        cliente.publish(TOPIC_LED, "rojo")
        cliente.publish(TOPIC_BUZZER, "1")
        cliente.publish("michigate/ia/decision", "Gato no autorizado (%.0f%%)" % (conf * 100))
    subir_firebase(uid or "desconocido", estado)


hay_gato = False
estado = None
t_ultimo_gato = 0
t_buzzer = 0
capturas_guardadas = 0

try:
    while True:
        if t_buzzer and time.time() - t_buzzer > 1:     # apaga el buzzer tras 1 s
            cliente.publish(TOPIC_BUZZER, "0")
            t_buzzer = 0

        if frame_nuevo:
            frame_nuevo = False
            img = ultimo_frame.copy()
            res = modelo(img, verbose=False, conf=CONFIANZA, classes=[CLASE_GATO])[0]
            anotada = res.plot()

            if len(res.boxes) > 0:
                t_ultimo_gato = time.time()
                conf = float(res.boxes.conf.max())
                uid = uid_valido()
                nuevo = "autorizado" if uid in AUTORIZADOS else "denegado"
                if (not hay_gato) or (estado == "denegado" and nuevo == "autorizado"):
                    hay_gato = True
                    estado = nuevo
                    aplicar(estado, uid, conf)
                    if estado == "denegado":
                        t_buzzer = time.time()
                    if capturas_guardadas < 5:
                        ruta = os.path.join(CARPETA, "deteccion_%d.png" % (capturas_guardadas + 1))
                        cv2.imwrite(ruta, cv2.resize(anotada, None, fx=2, fy=2))
                        registrar("captura guardada: " + ruta)
                        capturas_guardadas += 1
            elif hay_gato and time.time() - t_ultimo_gato > SEGUNDOS_SIN_GATO:
                hay_gato = False
                estado = None
                registrar("Sin gato -> servo cierra, LED apagado")
                cliente.publish(TOPIC_SERVO, "cerrar")
                cliente.publish(TOPIC_LED, "apagar")

            cv2.imshow("MichiGate - IA", cv2.resize(anotada, None, fx=2, fy=2))

        if cv2.waitKey(50) & 0xFF == ord("q"):
            break
except KeyboardInterrupt:
    pass
finally:
    cliente.publish(TOPIC_SERVO, "cerrar")
    cliente.publish(TOPIC_LED, "apagar")
    cliente.publish(TOPIC_BUZZER, "0")
    cliente.loop_stop()
    cv2.destroyAllWindows()