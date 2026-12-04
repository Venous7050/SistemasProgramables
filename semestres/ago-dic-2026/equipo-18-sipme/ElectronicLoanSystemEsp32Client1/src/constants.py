# ============================================
# Proyecto:  SIPME - Sistema Inteligente de Prestamo de Material Electronico
# Archivo:   constants.py
# Objetivo:  Define URL base de la API, broker MQTT y mapa del teclado 4x4.
# Equipo:    Christian de Jesus Ramirez Ramos (23240405), Diego Sanchez Arista (23241079), Mauricio Fernando Salcedo Olivares (23241151)
# Materia:   Sistemas Programables — ISC TecNM León
# Semestre:  ago-dic-2026
# ============================================

wifi_ssid = "TU_WIFI_SSID"
wifi_password = "TU_WIFI_PASSWORD"
api_base_uri = "http://192.168.137.45:8000/api"
mqtt_broker = "192.168.137.45"

keymap = [
    "D", "#", "0", "*",  
    "C", "9", "8", "7", 
    "B", "6", "5", "4", 
    "A", "3", "2", "1"   
]