# ============================================
# Proyecto: SmartLocker
# Archivo: configuracion.py
# Objetivo: Definir pines, tópicos, intervalos y parámetros del ESP32.
# Equipo: Mora Vazquez Christian Omar (23241074); Muñoz Vázquez Cesar Adrián (23240346); Martínez Barcenas Carlos Enrique (23240394).
# Materia: Sistemas Programables - ISC TecNM León
# Semestre: ago-dic-2026
# ============================================
# ============================================================
# configuracion
# ============================================================

OLED_SDA = 21
OLED_SCL = 22

# Sensores
DHT_PIN = 4
TRIG_PIN = 5
ECHO_PIN = 18
LDR_PIN = 34

# Actuadores
BUZZER_PIN = 25
RELAY_PIN = 23
RELAY_ACTIVO_LOW = True
SOLENOIDE_MS = 1500

# Ultrasonico: menor a 9 cm = hay paquete
DIST_OCUPADO_MAX_CM = 9.0

# LDR: True = 0 significa HAY LUZ (si falla, pon False)
LDR_LUZ_ES_0 = True

# Teclado 4x4
FILAS = [13, 12, 14, 27]
COLS = [26, 33, 32, 15]

TECLAS = [
    ["1", "2", "3", "A"],
    ["4", "5", "6", "B"],
    ["7", "8", "9", "C"],
    ["*", "0", "#", "D"],
]

# PIN de ejemplo. Cámbialo antes de usar el locker en una aplicación real.
PIN_CORRECTO = "2005"

WIFI_REDES = [
    ("HONOR", "CAMBIAR_CONTRASENA_WIFI"),
]

TIEMPO_ESPERA_WIFI_S = 12

BROKER = "broker.hivemq.com"
PUERTO = 1883
INTERVALO_REINTENTO_MQTT_MS = 10000

TOPIC_PREFIX = b"smartlocker/equipo_7_esp32_6b29c81d"
TOPIC_TEMP = TOPIC_PREFIX + b"/temp"
TOPIC_HUM = TOPIC_PREFIX + b"/hum"
TOPIC_DIST = TOPIC_PREFIX + b"/dist"
TOPIC_ESTADO = TOPIC_PREFIX + b"/estado"
TOPIC_CMD = TOPIC_PREFIX + b"/cmd"
TOPIC_FOTO = TOPIC_PREFIX + b"/foto"
TOPIC_ROSTRO = TOPIC_PREFIX + b"/rostro"
TOPIC_OCUPADO = TOPIC_PREFIX + b"/ocupado"
TOPIC_ALARMA = TOPIC_PREFIX + b"/alarma"

# Intervalos
INTERVALO_SENSORES_MS = 15000   # ultrasonido cada 15 s
INTERVALO_DHT_MS = 10000        # temp y humedad cada 10 s

# LDR: ABIERTO + 5 s sin luz → cerrar sistema
TIEMPO_OSCURO_CERRAR_MS = 5000

TIMEOUT_ROSTRO_MS = 8000
ESPERA_FOTO_MS = 3000