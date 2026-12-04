# MEOWGUARD — Sistemas Programables
# Integrantes: Mónica Moreno Torres (23241119) y Leonardo Gael Niño Cabrera (23240382)
# Archivo: firmware_ligero/battery.py
# Objetivo: Verificar mediante pruebas automatizadas los comportamientos descritos en este módulo.

ENABLED = True
GPIO = 34
R_TOP_OHMS = 100000
R_BOTTOM_OHMS = 22000
CALIBRATION = 1.0
EMPTY_V = 6.6
FULL_V = 8.4
REST_MS = 2000

def voltage_from_uv(microvolts):
    if microvolts is None or not 100000 <= microvolts < 2400000:
        raise ValueError('Lectura ADC fuera de rango; revisar divisor')
    volts = microvolts / 1000000 * (R_TOP_OHMS + R_BOTTOM_OHMS) / R_BOTTOM_OHMS
    volts *= CALIBRATION
    if not 4.0 <= volts <= 8.8:
        raise ValueError('Voltaje incompatible con pack 2S; revisar conexion/calibracion')
    return round(volts, 2)

def voltage_level_percent(volts):
    if volts is None:
        return None
    return max(0, min(100, round((volts - EMPTY_V) * 100 / (FULL_V - EMPTY_V))))
