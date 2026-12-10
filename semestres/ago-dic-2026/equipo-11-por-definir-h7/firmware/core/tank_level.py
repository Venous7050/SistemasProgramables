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
# Archivo: firmware/core/tank_level.py

"""Estimación de altura de llenado; volumen lineal solo con sección constante."""


def _finite(value):
    return type(value) in (int, float) and -float("inf") < value < float("inf")


def calculate_fill_percent(distance_cm, empty_distance_cm, full_distance_cm):
    """None si no hay lectura o calibración; ValueError si esta es incoherente.

    Sensor fijo vertical: vacío más distante que lleno. No mide volumen ni
    corrige geometría irregular, espuma, inclinación o la zona ciega del sensor.
    """
    if empty_distance_cm is None and full_distance_cm is None:
        return None
    if (not _finite(empty_distance_cm) or not _finite(full_distance_cm)
            or not 0 < full_distance_cm < empty_distance_cm):
        raise ValueError("Calibración requiere vacío > lleno > 0 cm")
    if not _finite(distance_cm) or distance_cm <= 0:
        return None
    percent = ((empty_distance_cm - distance_cm) /
               (empty_distance_cm - full_distance_cm)) * 100
    return max(0, min(100, percent))
