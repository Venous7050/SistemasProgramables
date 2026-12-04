# MEOWGUARD — Sistemas Programables
# Integrantes: Mónica Moreno Torres (23241119) y Leonardo Gael Niño Cabrera (23240382)
# Archivo: firmware_ligero/main.py
# Objetivo: Configurar la red y arrancar la aplicación modular con diagnóstico de memoria.

WIFI_SSID = 'NOMBRE_DE_TU_RED_WIFI'
WIFI_PASSWORD = 'CONTRASEÑA_DE_TU_WIFI'
FIREBASE_URL = 'https://meowguard-e1e06-default-rtdb.firebaseio.com/'
FIREBASE_AUTH_TOKEN = ''
import gc
from machine import Pin
for number in (13, 33, 27, 32):
    Pin(number, Pin.OUT, value=0)
gc.collect()
try:
    import firebase_config as config
    config.WIFI_SSID = WIFI_SSID
    config.WIFI_PASSWORD = WIFI_PASSWORD
    config.FIREBASE_URL = FIREBASE_URL
    config.FIREBASE_AUTH_TOKEN = FIREBASE_AUTH_TOKEN
    gc.collect()
    from wifi_connection import prepare_network
    print('Preparando WiFi antes de cargar la aplicacion; RAM libre:', gc.mem_free())
    prepare_network(config)
    gc.collect()
    print('Cargando modulos; RAM libre:', gc.mem_free())
    import app
    gc.collect()
    print('Iniciando MEOWGUARD; RAM libre:', gc.mem_free())
    app.run()
except (MemoryError, OSError) as error:
    for number in (13, 33, 27, 32):
        Pin(number, Pin.OUT, value=0)
    gc.collect()
    print('Fallo de arranque:', error)
    print('Ejecutar diagnostico_memoria.py y compartir el resultado.')
    raise
