# MEOWGUARD — Sistemas Programables
# Integrantes: Mónica Moreno Torres (23241119) y Leonardo Gael Niño Cabrera (23240382)
# Archivo: firebase_config.py
# Objetivo: Centralizar parámetros de Wi-Fi, Firebase, rutas y tiempos de comunicación.

"""Edit these values before uploading. AP MEOWGUARD remains available."""
WIFI_SSID = 'NOMBRE_DE_TU_RED_WIFI'
WIFI_PASSWORD = 'CONTRASEÑA_DE_TU_WIFI'
FIREBASE_URL = 'https://meowguard-e1e06-default-rtdb.firebaseio.com/'
FIREBASE_AUTH_TOKEN = ''  # Optional Firebase ID token; follow your database rules.
FIREBASE_ENABLED = True
FIREBASE_READ_COMMANDS = True
FIREBASE_SENSOR_PATH = 'sensores.json'
FIREBASE_COMMAND_PATH = 'actuadores/motores.json'
FIREBASE_UPLOAD_MS = 1500
FIREBASE_POLL_MS = 250
FIREBASE_TIMEOUT_S = 3
FIREBASE_MAX_COMMAND_AGE_MS = 2000
