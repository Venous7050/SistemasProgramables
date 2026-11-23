import network
import socket
import time
import ubinascii
import ujson
import urequests
import gc
import machine
from camera import Camera, GrabMode, PixelFormat, FrameSize
from umqtt.simple import MQTTClient

WIFI_SSID = "Nothing Phone (3)"
WIFI_PASS = "123456789"

FIREBASE_URL = "https://masaviva-27ba5-default-rtdb.firebaseio.com"
MQTT_BROKER  = "test.mosquitto.org"
TOPIC_PUB_CAM = b"masaviva/camara/url"
CLIENT_ID = b"masaviva_cam_" + ubinascii.hexlify(machine.unique_id())

# 1. Conectar al Wi-Fi
wlan = network.WLAN(network.STA_IF)
wlan.active(True)
if not wlan.isconnected():
    print(f"Conectando cámara a '{WIFI_SSID}'...", end="")
    wlan.connect(WIFI_SSID, WIFI_PASS)
    while not wlan.isconnected():
        print(".", end="")
        time.sleep(0.5)

ip = wlan.ifconfig()[0]
url_camara = f"http://{ip}"
print(f"\n✅ Cámara Wi-Fi Conectada! Link en vivo: {url_camara}")

# 2. Registrar la cámara en tu Firebase Realtime Database
try:
    gc.collect()
    datos_cam = {
        "estado": "TRANSMITIENDO EN VIVO",
        "ip": ip,
        "url_stream": url_camara
    }
    res = urequests.put(f"{FIREBASE_URL}/masaviva/camara.json", data=ujson.dumps(datos_cam))
    res.close()
    gc.collect()
    print("🔥 Link de cámara guardado en Firebase (/masaviva/camara)")
except Exception as e:
    print("⚠️ Aviso Firebase Cámara:", e)

# 3. Publicar el link de la cámara a tu celular por MQTT
try:
    mqtt = MQTTClient(CLIENT_ID, MQTT_BROKER, port=1883)
    mqtt.connect()
    mqtt.publish(TOPIC_PUB_CAM, url_camara, retain=True)
    mqtt.disconnect()
    print(f"📡 Link publicado en MQTT (masaviva/camara/url): {url_camara}")
except Exception as e:
    print("⚠️ Aviso MQTT Cámara:", e)

# 4. Inicializar cámara OV2640 en ESP32-S3
cam = Camera(
    data_pins=[11, 9, 8, 10, 12, 18, 17, 16],
    vsync_pin=6,
    href_pin=7,
    sda_pin=4,
    scl_pin=5,
    pclk_pin=13,
    xclk_pin=15,
    xclk_freq=20000000,
    powerdown_pin=-1,
    reset_pin=-1,
    pixel_format=PixelFormat.JPEG,
    frame_size=FrameSize.VGA,
    jpeg_quality=12,
    fb_count=2,
    grab_mode=GrabMode.LATEST
)
print("📷 ¡Cámara MasaViva transmitiendo en vivo!")
print(f"👉 Abre en tu navegador: {url_camara}")

# 5. Servidor Web de Video en Vivo (MJPEG)
srv = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
srv.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
srv.bind(("0.0.0.0", 80))
srv.listen(2)

while True:
    try:
        conn, addr = srv.accept()
        print("📱 Viendo masa madre desde:", addr)
        conn.recv(1024)
        conn.send(b"HTTP/1.1 200 OK\r\nContent-Type: multipart/x-mixed-replace; boundary=frame\r\n\r\n")
        while True:
            jpg = cam.capture()
            if jpg:
                conn.send(b"--frame\r\nContent-Type: image/jpeg\r\n\r\n")
                conn.send(jpg)
                conn.send(b"\r\n")
            time.sleep_ms(80)
    except Exception:
        try:
            conn.close()
        except Exception:
            pass