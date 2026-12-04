# MEOWGUARD — Sistemas Programables
# Integrantes: Mónica Moreno Torres (23241119) y Leonardo Gael Niño Cabrera (23240382)
# Archivo: firmware_ligero/mqtt_config.py
# Objetivo: Verificar mediante pruebas automatizadas los comportamientos descritos en este módulo.

ENABLED = True
PORT = 1883
PREFIX = 'meowguard/705e4af9'
COMMAND_TOPIC = PREFIX + '/cmd'
POWER_TOPIC = PREFIX + '/power/set'
STATUS_TOPIC = PREFIX + '/status'
POWER_STATE_TOPIC = PREFIX + '/power'
FRONT_TOPIC = PREFIX + '/front'
BATTERY_TOPIC = PREFIX + '/battery'
