# ==============================================================================
# Proyecto:    MasaViva - Incubadora inteligente de masa madre con IoT e IA
# Archivo:     HAL/esp32_principal/config.py
# Objetivo:    Juntar en un solo lugar toda la configuración del ESP32 principal
#              (Wi-Fi, MQTT, Firebase, tópicos, pines y parámetros de
#              fermentación) para no tener valores "regados" en el código.
# Integrantes: Juan Pablo Mateo Vázquez Ortega       No. control: 23240446
#              Diego Alejandro Morales Vega          No. control: 22240344
#              Christopher Leonardo Troncoso Ponce   No. control: 23240378
# Materia:     Sistemas Programables - Instituto Tecnológico de León
# Grupo:       7D            Maestra: Tapia Ibarra Ma Verónica
# Fecha:       Diciembre 2026
# ==============================================================================

# ---------------- Wi-Fi (2.4 GHz, el ESP32 no se conecta a 5 GHz) ----------------
WIFI_SSID = "NombreDeTuWifi"
WIFI_PASS = "TuContraseña"

# ---------------- Firebase Realtime Database ----------------
FIREBASE_URL = "https://masaviva-default-rtdb.firebaseio.com"
INTERVALO_FIREBASE_MS = 15000      # guardar un registro cada 15 s

# ---------------- MQTT ----------------
MQTT_BROKER = "test.mosquitto.org"
MQTT_PORT = 1883
INTERVALO_MQTT_MS = 3000           # publicar sensores cada 3 s

# Tópicos que PUBLICA el ESP32
TOPIC_PUB_DHT         = b"masaviva/sensor/dht"
TOPIC_PUB_TEMP        = b"masaviva/sensor/temp"
TOPIC_PUB_HUM         = b"masaviva/sensor/hum"
TOPIC_PUB_LUZ         = b"masaviva/sensor/luz"
TOPIC_PUB_TAPA        = b"masaviva/sensor/tapa"
TOPIC_PUB_CRECIMIENTO = b"masaviva/sensor/crecimiento"
TOPIC_PUB_RELE        = b"masaviva/sensor/rele"
TOPIC_PUB_ESTADO      = b"masaviva/estado"
TOPIC_PUB_ACCION      = b"masaviva/accion"      # confirma qué hizo el actuador
TOPIC_PUB_FOCO        = b"masaviva/sensor/foco"     # "ON (175 s)" / "OFF"
TOPIC_PUB_CAM_TOMAR   = b"masaviva/camara/tomar"    # le pide foto a la cámara al prender el foco

# Tópicos que ESCUCHA el ESP32
TOPIC_SUB_RELE        = b"masaviva/control/rele"     # ON / OFF / AUTO
TOPIC_SUB_BUZZER      = b"masaviva/control/buzzer"   # ON
TOPIC_SUB_IA          = b"masaviva/control/ia"       # NORMAL / PRONTO / LISTA (lo manda el servidor de IA)
TOPIC_SUB_FOCO        = b"masaviva/control/foco"     # ON / OFF (modo observación)

# ---------------- Pines (ESP32 DevKit) ----------------
PIN_LDR          = 34   # AO del módulo LDR
PIN_LED_VERDE    = 14
PIN_LED_AMARILLO = 27
PIN_LED_ROJO     = 12
PIN_RELE         = 26   # IN2 del módulo de relé de 2 canales -> K2 = plancha (calefactor)
PIN_FOCO         = 33   # IN1 del mismo módulo -> K1 = foco (COM y NO)
PIN_BUZZER       = 25
PIN_DHT          = 4
PIN_TRIG         = 5
PIN_ECHO         = 18
RELE_ACTIVO_EN_BAJO = True    # el módulo de 2 canales prende sus dos relés con 0

# ---------------- Parámetros de fermentación ----------------
TEMP_MIN = 24.0          # abajo de esto se prende el calefactor
TEMP_MAX = 28.0          # arriba de esto se apaga SIEMPRE (seguridad)
TEMP_APAGAR = 26.0       # histéresis: ya prendido, calienta hasta aquí
UMBRAL_TAPA_LUZ = 75     # % de luz a partir del cual se considera tapa abierta

# ---------------- Modo observación (foco) ----------------
FOCO_DURACION_S = 180    # el foco se apaga solo a los 3 min
FOCO_ESPERA_FOTO_MS = 1500   # espera a que el foco alumbre antes de pedir la foto

# Distancias del ultrasónico (se calibran con el frasco real)
DISTANCIA_FRASCO_VACIO = 16.0   # distancia con la masa recién alimentada (0 %)
DISTANCIA_MASA_LISTA   = 8.0    # distancia cuando la masa ya dobló (100 %)
MUESTRAS_ULTRASONICO   = 5      # lecturas por medición (se usa la mediana)
