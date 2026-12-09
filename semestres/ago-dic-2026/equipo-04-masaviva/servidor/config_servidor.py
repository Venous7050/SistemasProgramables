# ==============================================================================
# Proyecto:    MasaViva - Incubadora inteligente de masa madre con IoT e IA
# Archivo:     Servidor/config_servidor.py
# Objetivo:    Configuración del servidor de IA: bróker MQTT, tópicos, URL de
#              Firebase y los parámetros del modelo de predicción.
# Integrantes: Juan Pablo Mateo Vázquez Ortega       No. control: 23240446
#              Diego Alejandro Morales Vega          No. control: 22240344
#              Christopher Leonardo Troncoso Ponce   No. control: 23240378
# Materia:     Sistemas Programables - Instituto Tecnológico de León
# Grupo:       7D            Maestra: Tapia Ibarra Ma Verónica
# Fecha:       Diciembre 2026
# ==============================================================================

# ---------------- MQTT ----------------
MQTT_BROKER = "test.mosquitto.org"
MQTT_PORT = 1883

# Lo que el servidor ESCUCHA
TOPIC_CRECIMIENTO = "masaviva/sensor/crecimiento"   # ej. "45% (12.0 cm)"
TOPIC_TEMP        = "masaviva/sensor/temp"
TOPIC_REINICIAR   = "masaviva/ia/reiniciar"         # la web avisa "la acabo de alimentar"

# Lo que el servidor PUBLICA
TOPIC_PREDICCION  = "masaviva/ia/prediccion"        # JSON con la predicción (para la web)
TOPIC_ORDEN_IA    = "masaviva/control/ia"           # orden al ESP32: NORMAL / PRONTO / LISTA

# ---------------- Firebase ----------------
FIREBASE_URL = "https://masaviva-default-rtdb.firebaseio.com"
HORAS_HISTORIAL = 8          # al arrancar carga las últimas 8 h del historial
INTERVALO_FIREBASE_S = 60    # guarda la predicción en Firebase cada minuto

# ---------------- Modelo de IA ----------------
# Modo normal (masa madre real, tarda horas)
NORMAL = {
    "ventana_min": 120,      # usa los datos de las últimas 2 horas
    "lapso_min": 10,         # necesita al menos 10 minutos de datos
    "min_puntos": 5,
    "cada_seg": 20,          # guarda un punto cada 20 s
    "pronto_min": 30,        # "PRONTO" si faltan 30 minutos o menos
    "predecir_cada_s": 30,
}

# Modo demo (para el video: se simula el crecimiento subiendo un cartón
# debajo del ultrasónico, así que todo pasa en 1-2 minutos)
DEMO = {
    "ventana_min": 5,
    "lapso_min": 0.5,
    "min_puntos": 4,
    "cada_seg": 3,
    "pronto_min": 1,
    "predecir_cada_s": 6,
}
