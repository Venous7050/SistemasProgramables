# MEOWGUARD — Sistemas Programables
# Integrantes: Mónica Moreno Torres (23241119) y Leonardo Gael Niño Cabrera (23240382)
# Archivo: prueba_bateria.py
# Objetivo: Medir y mostrar batería en una prueba independiente del control de motores.

"""Standalone MicroPython test: GPIO34 ADC, without starting the motors.

Battery + -- 100 kohm -- GPIO34 -- 22 kohm -- common GND.
Never connect the battery directly to GPIO34.
Run from Thonny; keep this file named prueba_bateria.py.
"""
from machine import ADC, Pin
import time

adc = ADC(Pin(34))
adc.atten(ADC.ATTN_11DB)
if not hasattr(adc, 'read_uv'):
    raise RuntimeError('Se requiere MicroPython con ADC.read_uv()')

print('GPIO34 analogico; divisor 100 kohm / 22 kohm. Ctrl+C para terminar.')
try:
    while True:
        microvolts = sorted(adc.read_uv() for _ in range(9))[4]
        pin_volts = microvolts / 1000000
        if not 100000 <= microvolts < 2400000:
            print('ADC fuera del rango esperado ({:.3f} V reportados). '
                  'Bateria no calculable: desconectar GPIO34 y revisar divisor con multimetro.'.format(pin_volts))
        else:
            pack_volts = pin_volts * (100000 + 22000) / 22000
            if not 4.0 <= pack_volts <= 8.8:
                print('Lectura incompatible con pack 2S. Revisar resistencias, GND y conexion.')
            else:
                print('GPIO34: {:.3f} V | Bateria: {:.2f} V'.format(pin_volts, pack_volts))
        time.sleep_ms(500)
except KeyboardInterrupt:
    print('Prueba terminada.')
