# ==============================================================================
# Proyecto:    MasaViva - Incubadora inteligente de masa madre con IoT e IA
# Archivo:     HAL/esp32s3_cam/main.py
# Objetivo:    Firmware en MicroPython de la ESP32-S3 con cámara OV2640. Toma una
#              foto del frasco cada 15 s (o cuando la interfaz la pide) y la
#              manda en binario (JPEG) por MQTT a masaviva/camara/foto.
# Integrantes: Juan Pablo Mateo Vázquez Ortega       No. control: 23240446
#              Diego Alejandro Morales Vega          No. control: 22240344
#              Christopher Leonardo Troncoso Ponce   No. control: 23240378
# Materia:     Sistemas Programables - Instituto Tecnológico de León
# Grupo:       7D            Maestra: Tapia Ibarra Ma Verónica
# Fecha:       Diciembre 2026
# ==============================================================================
import gc
import time
import machine
import network
import ubinascii
from umqtt.simple import MQTTClient
import camera   # lo trae el firmware de MicroPython con soporte de cámara

# ---------------- Configuración ----------------
WIFI_SSID = "NombreDeTuWifi"
WIFI_PASS = "TuContraseña"

MQTT_BROKER = "test.mosquitto.org"
MQTT_PORT = 1883
CLIENT_ID = b"masaviva_cam_" + ubinascii.hexlify(machine.unique_id())

TOPIC_FOTO   = b"masaviva/camara/foto"     # aquí va el JPEG
TOPIC_TOMAR  = b"masaviva/camara/tomar"    # la página pide una foto
TOPIC_ESTADO = b"masaviva/camara/estado"   # avisos de la cámara
INTERVALO_FOTO_MS = 15000                  # una foto cada 15 s

# Pines de la OV2640 en la ESP32-S3 (los mismos de la versión anterior de la cámara)
PINES = dict(d0=11, d1=9, d2=8, d3=10, d4=12, d5=18, d6=17, d7=16,
             xclk=15, pclk=13, vsync=6, href=7, siod=4, sioc=5,
             pwdn=-1, reset=-1)


# ---------------- HAL de la cámara ----------------
class CamaraOV2640:
    """Todo lo que toca la cámara está aquí. Si el firmware cambia la forma de
    llamarla, solo se modifica esta clase."""

    def iniciar(self):
        # Prueba combinaciones de menor a mayor ahorro de memoria hasta que una sirva
        intentos = (
            (camera.PSRAM, camera.FRAME_QVGA,  "QVGA 320x240 en PSRAM"),
            (camera.PSRAM, camera.FRAME_HQVGA, "HQVGA 240x176 en PSRAM"),
            (camera.DRAM,  camera.FRAME_HQVGA, "HQVGA 240x176 en RAM"),
            (camera.DRAM,  camera.FRAME_QQVGA, "QQVGA 160x120 en RAM"),
        )
        for lugar, tamano, nombre in intentos:
            try:
                camera.init(0, format=camera.JPEG, framesize=tamano,
                            xclk_freq=camera.XCLK_20MHz, fb_location=lugar, **PINES)
                print("Cámara iniciada:", nombre)
                return True
            except Exception as e:
                print("No sirvió", nombre, "->", e)
                try:
                    camera.deinit()
                except Exception:
                    pass
        return False

    def foto(self):
        camera.capture()          # la primera sale vieja, se tira
        return camera.capture()   # esta ya es la actual (bytes JPEG)


# ---------------- Wi-Fi y MQTT ----------------
pedir_foto = False


def conectar_wifi():
    wlan = network.WLAN(network.STA_IF)
    wlan.active(True)
    if not wlan.isconnected():
        print("Conectando a Wi-Fi...")
        wlan.connect(WIFI_SSID, WIFI_PASS)
        intentos = 0
        while not wlan.isconnected() and intentos < 40:
            time.sleep(0.5)
            intentos += 1
    if wlan.isconnected():
        print("Wi-Fi conectado, IP:", wlan.ifconfig()[0])
        return True
    print("No se pudo conectar al Wi-Fi")
    return False


def al_recibir(topico, mensaje):
    """La página mandó 'foto': se marca para tomarla en el siguiente ciclo."""
    global pedir_foto
    if topico == TOPIC_TOMAR:
        pedir_foto = True


def conectar_mqtt():
    c = MQTTClient(CLIENT_ID, MQTT_BROKER, port=MQTT_PORT, keepalive=60)
    c.set_callback(al_recibir)
    c.connect()
    c.subscribe(TOPIC_TOMAR)
    c.publish(TOPIC_ESTADO, b"CAMARA EN LINEA")
    print("Conectado a MQTT")
    return c


# ---------------- Programa principal ----------------
def main():
    global pedir_foto
    cam = CamaraOV2640()
    if not cam.iniciar():
        print("No se pudo iniciar la cámara. Revisa el cable plano y el firmware")
        return

    client = None
    primera = True              # para mandar una foto apenas arranca
    ultima = time.ticks_ms()

    while True:
        try:
            if client is None:
                conectar_wifi()
                client = conectar_mqtt()

            client.check_msg()  # revisa si la página pidió foto

            ahora = time.ticks_ms()
            if pedir_foto or primera or time.ticks_diff(ahora, ultima) >= INTERVALO_FOTO_MS:
                pedir_foto = False
                primera = False
                ultima = ahora
                gc.collect()
                img = cam.foto()
                if img:
                    client.publish(TOPIC_FOTO, img)
                    print("Foto enviada:", len(img), "bytes")
                else:
                    client.publish(TOPIC_ESTADO, b"ERROR: no se pudo tomar la foto")
                img = None
                gc.collect()

            time.sleep_ms(100)

        except Exception as e:
            print("Reconectando...", e)
            client = None
            time.sleep(3)


main()