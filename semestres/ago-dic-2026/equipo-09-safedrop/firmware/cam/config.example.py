# Proyecto: SafeDrop IA | Equipo 09
# Objetivo: Configurar la cámara con parámetros de ejemplo sin credenciales reales.
# Integrantes: Alan Medina Rivas (23240426); Víctor Hugo Ojeda Cabrera (23240390)
# Materia: Sistemas Programables | ISC TecNM León | ago-dic-2026

# ============================================
# Proyecto: SafeDrop IA
# Archivo: config.example.py
# Objetivo: Plantilla de red y MQTT de la ESP32-S3.
# Equipo: 09 - Alan Medina Rivas (23240426); Victor Hugo Ojeda Cabrera (23240390)
# Materia: Sistemas Programables - ISC TecNM Leon
# Semestre: ago-dic-2026
# ============================================

# Copiar este archivo como config.py en la ESP32-S3. NO subir config.py a Git.
WIFI_SSID = "TU_WIFI"
WIFI_PASSWORD = "TU_PASSWORD"
BROKER_IP = "192.168.1.100"  # IPv4 de la PC con Mosquitto
# Broker de laboratorio sin autenticacion MQTT; None desactiva usuario y clave.
MQTT_USER = None
MQTT_PASS = None
# Solo para volver a ejecutar el firmware TCP antiguo si se necesita:
SERVER_IP = BROKER_IP
SERVER_PORT = 5000
