"""
Proyecto: MichiGate AI - Sistema IoT de Control de Acceso Selectivo para Mascotas
Integrantes: Angel Ricardo Hernández Nava, Uriel Sebastián Herrera Hermosillo
Objetivo: Captura continua de cuadros RGB565 (320x240 px) desde el sensor OV2640 en Freenove ESP32-WROVER-CAM y envío binario por MQTT.
"""
import time
import network
import machine
from umqtt.simple import MQTTClient

try:
    from camera import Camera, GrabMode, PixelFormat, FrameSize
    USA_CLASE_CAMERA = True
except ImportError:
    import camera
    USA_CLASE_CAMERA = False

# --- 1. Configuracion de Red (debe coincidir con COM7 e ipconfig de tu laptop) ---
WIFI_SSID = "Mega_2.4G_A6A4"
WIFI_PASS = "QsEZSdtZ"
BROKER = "192.168.1.13"
PORT = 1883
CLIENT_ID = "esp32_michigate_cam"
TOPIC_FRAME = b"michigate/cam/frame"

def reiniciar_camara(motivo="Reinicio de camara"):
    print(motivo)
    if not USA_CLASE_CAMERA:
        try:
            camera.deinit()
        except Exception:
            pass
    time.sleep_ms(250)
    machine.reset()

# Ventana de 5 s al encender para poder detener con Thonny si conectas USB
time.sleep(5)

# Watchdog: reinicia automaticamente la camara si el driver OV2640 o Wi-Fi se congela > 15 s
wdt = machine.WDT(timeout=15000)

# --- 2. Conexion Wi-Fi y MQTT ---
def conectar_wifi():
    wlan = network.WLAN(network.STA_IF)
    ciclos = 0
    while True:
        wdt.feed()
        try:
            try:
                wlan.disconnect()
            except Exception:
                pass
            wlan.active(False)
            time.sleep(0.5)
            wlan.active(True)
            time.sleep(0.5)
            wlan.connect(WIFI_SSID, WIFI_PASS)
            intentos = 0
            while not wlan.isconnected() and intentos < 30:
                wdt.feed()
                time.sleep(0.5)
                intentos += 1
            if wlan.isconnected():
                print("Camara Wi-Fi conectado:", wlan.ifconfig()[0])
                return wlan
            ciclos += 1
            if ciclos >= 2:
                reiniciar_camara("Sin Wi-Fi tras 2 ciclos, reiniciando camara...")
        except OSError as e:
            reiniciar_camara("Error modulo Wi-Fi camara: " + str(e))

def on_message(topic, msg):
    t = topic.decode().strip()
    m = msg.decode().strip().lower()
    if t in ("michigate/cam/cmd", "michigate/system/cmd"):
        if m in ("reset", "reiniciar", "reset_cam"):
            reiniciar_camara("Reinicio remoto recibido por MQTT")

def conectar_mqtt():
    c = MQTTClient(CLIENT_ID, BROKER, port=PORT, keepalive=30)
    c.set_callback(on_message)
    intentos = 0
    while True:
        wdt.feed()
        try:
            c.connect()
            c.subscribe(b"michigate/cam/cmd")
            c.subscribe(b"michigate/system/cmd")
            print("Camara conectada a Mosquitto:", BROKER)
            return c
        except Exception as e:
            intentos += 1
            print("Esperando a Mosquitto:", e)
            if intentos >= 10:
                reiniciar_camara("Mosquitto no responde tras 10 intentos, reiniciando camara...")
            time.sleep(2)

# --- 3. Inicializacion del Sensor OV2640 ---
def iniciar_camara():
    wdt.feed()
    try:
        if USA_CLASE_CAMERA:
            try:
                return Camera(
                    data_pins=[4, 5, 18, 19, 36, 39, 34, 35],
                    vsync_pin=25, href_pin=23, sda_pin=26, scl_pin=27,
                    pclk_pin=22, xclk_pin=21, xclk_freq=10000000,
                    powerdown_pin=-1, reset_pin=-1,
                    pixel_format=PixelFormat.RGB565,
                    frame_size=FrameSize.QVGA,
                    grab_mode=GrabMode.LATEST,
                    fb_count=2
                )
            except TypeError:
                return Camera(
                    pixel_format=PixelFormat.RGB565,
                    frame_size=FrameSize.QVGA,
                    grab_mode=GrabMode.LATEST,
                    fb_count=2
                )
        else:
            try:
                camera.deinit()
                time.sleep_ms(200)
            except Exception:
                pass
            camera.init(
                0,
                format=camera.RGB565,
                framesize=camera.FRAME_QVGA,
                xclk_freq=camera.XCLK_10MHz,
                fb_location=camera.PSRAM
            )
            return None
    except Exception as e:
        reiniciar_camara("Fallo al iniciar sensor OV2640: " + str(e))

wlan = conectar_wifi()
client = conectar_mqtt()
cam = iniciar_camara()
print("Sensor OV2640 listo y enviando video")

fallos_consecutivos = 0

# --- 4. Bucle Principal ---
while True:
    try:
        wdt.feed()
        client.check_msg()
        frame = cam.capture() if USA_CLASE_CAMERA else camera.capture()
        if frame:
            client.publish(TOPIC_FRAME, frame)
            fallos_consecutivos = 0
        else:
            fallos_consecutivos += 1
            if fallos_consecutivos >= 5:
                reiniciar_camara("Camara sin fotogramas, reiniciando...")
        time.sleep_ms(300)
    except Exception as e:
        fallos_consecutivos += 1
        print("Reconectando camara:", e)
        if fallos_consecutivos >= 3:
            reiniciar_camara("3 errores consecutivos en camara, reiniciando...")
        time.sleep(1)
        if not wlan.isconnected():
            wlan = conectar_wifi()
        client = conectar_mqtt()