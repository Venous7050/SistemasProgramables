# NAUTILUS-V6 | ENCABEZADO ACADEMICO
# Institucion: Tecnologico Nacional de Mexico, Campus Leon
# Materia: Sistemas Programables
# Periodo: Agosto - Diciembre 2026
# Proyecto: NAUTILUS-V6
# Equipo: 11
# Integrantes:
#   Gonzalez Valderrama Carla Navil
#   Torres Juarez Fabian
#   Campos Govea Johan Yohed
# Archivo: firmware/core/clock.py

"""Pausa portable. No utiliza contadores absolutos susceptibles a desbordar."""

import time


def sleep_ms(milliseconds):
    if hasattr(time, "sleep_ms"):
        time.sleep_ms(milliseconds)
    else:
        time.sleep(milliseconds / 1000)
