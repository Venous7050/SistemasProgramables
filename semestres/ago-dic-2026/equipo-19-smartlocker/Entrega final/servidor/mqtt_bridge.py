# ============================================
# Proyecto: SmartLocker
# Archivo: mqtt_bridge.py
# Objetivo: Iniciar el flujo de reconocimiento facial y comunicacion MQTT.
# Equipo: Mora Vazquez Christian Omar (23241074); Munoz Vazquez Cesar Adrian (23240346); Martinez Barcenas Carlos Enrique (23240394).
# Materia: Sistemas Programables - ISC TecNM Leon
# Semestre: ago-dic-2026
# ============================================
"""Punto de entrada solicitado para el proceso de reconocimiento/MQTT."""
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "ia"))
from reconocer import main

if __name__ == "__main__":
    main()
