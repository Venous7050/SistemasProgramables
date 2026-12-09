import network
import time
from machine import Pin, PWM
from umqtt.simple import MQTTClient

# ==========================================
# 1. CONFIGURACIÓN DE RED Y MQTT
# ==========================================
WIFI_SSID = "HolaNoTeConectes"
WIFI_PASS = "yiyi10196"

MQTT_BROKER = "10.58.115.155"
MQTT_PORT = 1883
MQTT_USER = "admin"
MQTT_PASS = "MiClave2026"
CLIENT_ID = "esp32_persiana_auraguard"
TOPICO_SERVO = b"auraguard/actuadores/servo/cmd"

# ==========================================
# 2. SERVO (PIN 13)
# ==========================================
servo = PWM(Pin(13), freq=50)
servo.duty(0)

DETENER = 77
GIRO_SUBIR = 110        # sube / abre (reposo)
TIEMPO_SUBIR = 27.0     # 9 vueltas
GIRO_BAJAR = 44         # baja / cierra (intruso)
TIEMPO_BAJAR = 30.0     # 9 vueltas

ARCHIVO_ESTADO = "estado_persiana.txt"


# ==========================================
# 3. ESTADO GUARDADO EN FLASH
# ==========================================
def guardar_estado(estado):
    try:
        with open(ARCHIVO_ESTADO, "w") as f:
            f.write(estado)
    except OSError as e:
        print("No se pudo guardar el estado:", e)


def leer_estado():
    try:
        with open(ARCHIVO_ESTADO, "r") as f:
            return f.read().strip()
    except OSError:
        return "ARRIBA"   # primera vez: se asume arriba


# ==========================================
# 4. MOVIMIENTO
# ==========================================
def mover(duty, seg):
    servo.duty(duty)
    time.sleep(seg)
    servo.duty(DETENER)
    time.sleep(0.5)
    servo.duty(0)


def bajar_persiana():
    """Intruso detectado."""
    if leer_estado() == "ABAJO":
        print("La persiana ya está abajo. Ignorando orden.")
        return
    print("Intruso detectado -> Bajando persiana...")
    guardar_estado("MOVIENDO")
    mover(GIRO_BAJAR, TIEMPO_BAJAR)
    guardar_estado("ABAJO")
    print("Persiana cerrada.")


def subir_persiana():
    """Acceso autorizado / sistema desarmado."""
    if leer_estado() == "ARRIBA":
        print("La persiana ya está arriba. Ignorando orden.")
        return
    print("Subiendo persiana...")
    guardar_estado("MOVIENDO")
    mover(GIRO_SUBIR, TIEMPO_SUBIR)
    guardar_estado("ARRIBA")
    print("Persiana abierta.")


def revisar_persiana_al_inicio():
    estado = leer_estado()
    print("Estado guardado de la persiana:", estado)
    if estado == "ARRIBA":
        print("Persiana arriba. No se hace nada.")
    else:
        print("Persiana NO está arriba. Subiéndola...")
        subir_persiana()


# ==========================================
# 5. WI-FI Y MQTT
# ==========================================
def conectar_wifi():
    wlan = network.WLAN(network.STA_IF)
    wlan.active(True)
    if not wlan.isconnected():
        print("Conectando a Wi-Fi...")
        wlan.connect(WIFI_SSID, WIFI_PASS)
        while not wlan.isconnected():
            time.sleep(0.5)
    print("Wi-Fi conectado. IP:", wlan.ifconfig()[0])


def mensaje_recibido(topic, msg):
    comando = msg.decode("utf-8").strip().upper()
    print("Orden recibida en [{}]: {}".format(topic.decode(), comando))

    if comando in ("BAJAR", "CERRAR", "ON", "1"):
        bajar_persiana()
    elif comando in ("SUBIR", "ABRIR", "OFF", "0"):
        subir_persiana()


def conectar_mqtt():
    client = MQTTClient(
        CLIENT_ID, MQTT_BROKER, port=MQTT_PORT,
        user=MQTT_USER, password=MQTT_PASS, keepalive=60
    )
    client.set_callback(mensaje_recibido)
    client.connect()
    client.subscribe(TOPICO_SERVO)
    print("Conectado a Mosquitto ({}) y escuchando persiana...".format(MQTT_BROKER))
    return client


# ==========================================
# 6. INICIO Y BUCLE PRINCIPAL
# ==========================================
time.sleep(2)
revisar_persiana_al_inicio()
conectar_wifi()
cliente = conectar_mqtt()

while True:
    try:
        cliente.check_msg()
        time.sleep(0.1)
    except OSError:
        print("Se perdió conexión MQTT, reconectando...")
        time.sleep(2)
        try:
            cliente = conectar_mqtt()
        except Exception:
            pass
