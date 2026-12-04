# MEOWGUARD — Sistemas Programables
# Integrantes: Mónica Moreno Torres (23241119) y Leonardo Gael Niño Cabrera (23240382)
# Archivo: firmware_ligero/diagnostico_memoria.py
# Objetivo: Imprimir información de memoria para investigar fallos de arranque.

import gc
import sys
import os
gc.collect()
print('MicroPython:', sys.version)
print('Placa:', os.uname())
print('RAM libre:', gc.mem_free())
print('RAM usada:', gc.mem_alloc())
print('Formato MPY:', getattr(sys.implementation, '_mpy', 'desconocido'))
try:
    import esp32
    print('Heap nativo WiFi:', esp32.idf_heap_info(esp32.HEAP_DATA))
except (ImportError, AttributeError):
    print('Heap nativo WiFi: no disponible en esta version')
print('Archivos:', os.listdir())
