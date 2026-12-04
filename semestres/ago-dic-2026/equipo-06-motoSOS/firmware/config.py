# PROYECTO: MotoSOS
# MATERIA: Sistemas Programables
# INTEGRANTES:
# Alan Mauricio Martínez Coronado — 23240005
# Emmanuel Alejandro García Silva — 23240007
# Cristobal Guerrero Fernandez — 23240014
# OBJETIVO: Pines, umbrales y topicos compartidos del firmware.
# Pines confirmados en el firmware original.
VERSION_FIRMWARE = '3.0.0-ack-gps'
SDA_I2C = 21
SCL_I2C = 22
FRECUENCIA_I2C = 50000
PIN_DHT = 15
PIN_BUZZER = 18
PIN_VENTILADOR = 19
PIN_VIBRADOR = 13
PIN_CANCELAR = 4
# Montaje verificado por UART y por el usuario el 2026-11-04:
# TX del GPS -> GPIO27 (RX de la ESP32). El par TX de la ESP32 queda en GPIO26.
PIN_GPS_TX_ESP32 = 26
PIN_GPS_RX_ESP32 = 27
GPS_BAUDIOS = 9600

# Hardware
DIR_MAX30102 = 0x57
DIR_MPU6050 = 0x68
UMBRAL_VENTILADOR_C = 22  # Original enviado por usuario: >22 C.
UMBRAL_IMPACTO_G = 1.5
UMBRAL_REARME_G = 1.2
VENTANA_CANCELACION_MS = 5000
INMUNIDAD_CANCELACION_MS = 3000
INMUNIDAD_CONFIRMACION_MS = 15000
INMUNIDAD_COMANDO_MANUAL_MS = 2000

# Publicacion: NO modificar sin cambiar tambien el puente Python.
TOP_ACELERACION = b'motosos/aceleracion'
TOP_TEMPERATURA = b'motosos/temperatura'
TOP_PULSO = b'motosos/pulso'
TOP_UBICACION = b'motosos/ubicacion'
TOP_GPS_ESTADO = b'motosos/gps/estado'
TOP_ALERTA = b'motosos/alerta'
TOP_EMERGENCIA = b'motosos/emergencia/confirmada'
TOP_ACTUADORES_ESTADO = b'motosos/actuadores/estado'
TOP_DISPOSITIVO_ESTADO = b'motosos/dispositivo/estado'

# Suscripciones remotas, conservadas.
TOP_BUZZER_CMD = b'motosos/buzzer/cmd'
TOP_VENTILADOR_CMD = b'motosos/ventilador/cmd'
TOP_VIBRADOR_CMD = b'motosos/vibrador/cmd'
TOP_CANCELAR_CMD = b'motosos/cancelar/cmd'
TOPICOS_COMANDOS = (TOP_BUZZER_CMD, TOP_VENTILADOR_CMD,
                    TOP_VIBRADOR_CMD, TOP_CANCELAR_CMD)

BROKER_MQTT = 'broker.hivemq.com'  # SOLO DEMOSTRACIONES EN AMBIENTE CONTROLADO
PUERTO_MQTT = 1883
ID_CLIENTE_MQTT = 'moto_sos_esp32_final'

TELEMETRIA_MS = 2000
LECTURA_MPU_MS = 30
REINTENTO_MAX_MS = 3000
REINTENTO_MPU_MS = 5000
REINTENTO_MQTT_MS = 5000
REINTENTO_WIFI_MS = 10000
TIMEOUT_WIFI_MS = 30000
GPS_FIX_VIGENCIA_MS = 30000
# Un ON u OFF remoto del ventilador prevalece durante este tiempo. Despues,
# el control automatico por temperatura se recupera sin bloquear el loop.
VENTILADOR_MANUAL_MS = 60000
