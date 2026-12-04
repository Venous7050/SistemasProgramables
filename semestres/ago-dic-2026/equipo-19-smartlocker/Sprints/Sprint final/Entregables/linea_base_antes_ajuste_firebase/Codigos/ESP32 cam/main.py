# Proyecto: SmartLocker
# Archivo: Sprints/Sprint final/Entregables/linea_base_antes_ajuste_firebase/Codigos/ESP32 cam/main.py
# Objetivo: Capturar imágenes con la ESP32-WROVER-E, atender HTTP y MQTT y registrar accesos.
# Equipo: Carlos Enrique Martínez Bárcenas (23240394); Christian Omar Mora Vázquez (23241074); César Adrián Muñoz Vázquez (23240346).
# Materia: Sistemas Programables — ISC TecNM León
# Semestre: ago-dic-2026
# ============================================

# ==========================================
# ESP32-CAM - MQTT con HTTP para IA y se envia a Firebase
# foto=1 =sube acceso a Firebase
# rostro=1= captura foto para que la PC la pida por HTTP
# ==========================================
import network
import socket
import time
import gc
import camera
import urequests
import ubinascii
import ntptime
import ujson
import machine
from umqtt.simple import MQTTClient

SSID = "HONOR"
PASSWORD = "CAMBIAR_CONTRASENA_WIFI"

BROKER = "broker.hivemq.com"
TOPIC_FOTO = b"smartlocker/equipo_7_esp32_6b29c81d/foto"
TOPIC_ROSTRO = b"smartlocker/equipo_7_esp32_6b29c81d/rostro"

FIREBASE_URL = "https://smartlocker-77c2e-default-rtdb.firebaseio.com/accesos.json"
OFFSET_HORAS = -6 

WIDTH = 160
HEIGHT = 120
FRAME_BYTES = WIDTH * HEIGHT * 2

# Ultima foto para la IA 
foto_ia = None


def conectar_wifi():
    wlan = network.WLAN(network.STA_IF)
    wlan.active(True)
    if not wlan.isconnected():
        print("Conectando WiFi...")
        wlan.connect(SSID, PASSWORD)
        t0 = time.ticks_ms()
        while not wlan.isconnected():
            if time.ticks_diff(time.ticks_ms(), t0) > 15000:
                raise RuntimeError("Timeout WiFi")
            time.sleep(0.5)
    print("WiFi OK:", wlan.ifconfig()[0])
    return wlan


def sincronizar_hora(obligatorio=False):
    print("Sincronizando hora (NTP)...")
    try:
        ntptime.host = "pool.ntp.org"
    except Exception:
        pass

    for i in range(5):
        try:
            ntptime.settime()  # UTC
            t = time.localtime(time.time() + OFFSET_HORAS * 3600)
            print(
                "Hora local OK: {:04d}-{:02d}-{:02d} {:02d}:{:02d}:{:02d}".format(
                    t[0], t[1], t[2], t[3], t[4], t[5]
                )
            )
            if t[0] < 2024:
                print("Año raro tras NTP, reintento...")
                time.sleep(1)
                continue
            return True
        except Exception as e:
            print("NTP intento", i + 1, ":", e)
            time.sleep(1)

    print("NTP no pudo sincronizar")
    if obligatorio:
        raise RuntimeError("Sin hora NTP")
    return False


def hora_local_str():
    tcheck = time.localtime(time.time() + OFFSET_HORAS * 3600)
    if tcheck[0] < 2024:
        sincronizar_hora(obligatorio=False)

    t = time.localtime(time.time() + OFFSET_HORAS * 3600)
    return "{:04d}-{:02d}-{:02d} {:02d}:{:02d}:{:02d}".format(
        t[0], t[1], t[2], t[3], t[4], t[5]
    )


def iniciar_camara():
    print("Iniciando camara...")
    try:
        camera.deinit()
    except Exception:
        pass
    time.sleep(0.2)
    camera.init(
        0,
        d0=4, d1=5, d2=18, d3=19,
        d4=36, d5=39, d6=34, d7=35,
        format=camera.RGB565,
        framesize=camera.FRAME_QQVGA,
        xclk_freq=camera.XCLK_10MHz,
        href=23,
        vsync=25,
        reset=-1,
        pwdn=-1,
        sioc=27,
        siod=26,
        xclk=21,
        pclk=22,
        fb_location=camera.PSRAM
    )
    time.sleep(0.3)
    print("Camara OK")


def capturar():
    gc.collect()
    foto = camera.capture()
    if foto is None or len(foto) != FRAME_BYTES:
        return None
    return foto


def subir_firebase(foto):
    gc.collect()
    sincronizar_hora(obligatorio=False)

    b64 = ubinascii.b2a_base64(foto).decode().replace("\n", "")
    gc.collect()

    hora = hora_local_str()
    print("Hora a guardar:", hora)

    if int(hora[:4]) < 2024:
        print("AVISO: hora sigue mal (revisa NTP / internet de la CAM)")

    datos = {
        "hora": hora,
        "formato": "RGB565",
        "ancho": WIDTH,
        "alto": HEIGHT,
        "foto": b64,
        "metodo": "acceso"
    }
    cuerpo = ujson.dumps(datos)
    print("Subiendo a Firebase...", hora)
    r = urequests.post(
        FIREBASE_URL,
        data=cuerpo,
        headers={"Content-Type": "application/json"}
    )
    codigo = r.status_code
    r.close()
    print("Firebase HTTP:", codigo)
    return codigo in (200, 201)


def on_mqtt(topic, msg):
    global foto_ia
    t = topic.decode() if isinstance(topic, bytes) else str(topic)
    m = msg.decode().strip() if isinstance(msg, bytes) else str(msg).strip()
    print("MQTT:", t, "->", m)

    # Abrir por PIN/app 
    if t.endswith("/foto") and m == "1":
        foto = capturar()
        if foto:
            try:
                subir_firebase(foto)
            except Exception as e:
                print("Error Firebase:", e)
                gc.collect()
        else:
            print("Capture fallo (foto acceso)")

    # Modo rostro (tecla A) 
    elif t.endswith("/rostro") and m == "1":
        foto = capturar()
        if foto:
            foto_ia = foto
            print("Foto IA lista. PC puede pedir /foto_ia")
        else:
            foto_ia = None
            print("Capture fallo (foto IA)")


def conectar_mqtt():
    cid = b"cam-" + ubinascii.hexlify(machine.unique_id())
    c = MQTTClient(cid, BROKER, port=1883, keepalive=60)
    c.set_callback(on_mqtt)
    c.connect()
    c.subscribe(TOPIC_FOTO)
    c.subscribe(TOPIC_ROSTRO)
    print("MQTT OK:", BROKER)
    print("Escuchando: foto + rostro")
    return c


def enviar_todo(sock, data):
    mv = memoryview(data)
    while len(mv):
        n = sock.send(mv)
        mv = mv[n:]


def atender_http(cliente):
    global foto_ia
    try:
        cliente.settimeout(2)
        req = cliente.recv(512)
        if not req:
            return
        linea = req.split(b"\r\n", 1)[0]
        partes = linea.split()
        if len(partes) < 2:
            return
        ruta = partes[1].split(b"?", 1)[0]

        if ruta == b"/foto_ia":
            if foto_ia is None:
                body = b"NO_PHOTO"
                hdr = (
                    "HTTP/1.1 404 Not Found\r\n"
                    "Content-Type: text/plain\r\n"
                    "Content-Length: {}\r\n"
                    "Connection: close\r\n\r\n"
                ).format(len(body)).encode()
                enviar_todo(cliente, hdr + body)
            else:
                body = foto_ia
                hdr = (
                    "HTTP/1.1 200 OK\r\n"
                    "Content-Type: application/octet-stream\r\n"
                    "Content-Length: {}\r\n"
                    "Access-Control-Allow-Origin: *\r\n"
                    "Connection: close\r\n\r\n"
                ).format(len(body)).encode()
                enviar_todo(cliente, hdr)
                enviar_todo(cliente, body)
                print("HTTP: envie foto IA (", len(body), "bytes)")
        else:
            body = b"SmartLocker CAM. Use /foto_ia"
            hdr = (
                "HTTP/1.1 200 OK\r\n"
                "Content-Type: text/plain\r\n"
                "Content-Length: {}\r\n"
                "Connection: close\r\n\r\n"
            ).format(len(body)).encode()
            enviar_todo(cliente, hdr + body)
    except Exception as e:
        print("HTTP error:", e)
    finally:
        try:
            cliente.close()
        except Exception:
            pass


# inicio 
wlan = conectar_wifi()
sincronizar_hora(obligatorio=False)
iniciar_camara()

cliente_mqtt = None
ultimo_mqtt = time.ticks_ms()

srv = socket.socket()
srv.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
srv.bind(("0.0.0.0", 80))
srv.listen(2)
srv.settimeout(0.2)
print("HTTP en puerto 80  →  http://{}/foto_ia".format(wlan.ifconfig()[0]))
print("Listo.")

while True:
    # MQTT
    try:
        if cliente_mqtt is None:
            if time.ticks_diff(time.ticks_ms(), ultimo_mqtt) > 5000:
                try:
                    cliente_mqtt = conectar_mqtt()
                except Exception as e:
                    print("MQTT fallo:", e)
                    cliente_mqtt = None
                ultimo_mqtt = time.ticks_ms()
        else:
            cliente_mqtt.check_msg()
    except Exception as e:
        print("MQTT perdido:", e)
        try:
            cliente_mqtt.disconnect()
        except Exception:
            pass
        cliente_mqtt = None
        ultimo_mqtt = time.ticks_ms()

    # HTTP 
    try:
        cl, addr = srv.accept()
        atender_http(cl)
    except OSError:
        pass

    time.sleep(0.05)