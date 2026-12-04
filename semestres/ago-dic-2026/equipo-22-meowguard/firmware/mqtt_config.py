# MEOWGUARD — Sistemas Programables
# Integrantes: Mónica Moreno Torres (23241119) y Leonardo Gael Niño Cabrera (23240382)
# Archivo: mqtt_config.py
# Objetivo: Definir puerto, prefijo y tópicos del broker MQTT local.

"""Local MQTT broker. MQTT Dash address: 192.168.4.1, port: 1883."""
ENABLED = True
PORT = 1883
PREFIX = 'meowguard/705e4af9'
COMMAND_TOPIC = PREFIX + '/cmd'
POWER_TOPIC = PREFIX + '/power/set'
STATUS_TOPIC = PREFIX + '/status'
POWER_STATE_TOPIC = PREFIX + '/power'
FRONT_TOPIC = PREFIX + '/front'
BATTERY_TOPIC = PREFIX + '/battery'
