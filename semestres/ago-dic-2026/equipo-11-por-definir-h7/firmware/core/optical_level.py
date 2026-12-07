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
# Archivo: firmware/core/optical_level.py

"""Conversión aproximada para GP2Y0A41SK0F; requiere validación del montaje."""
from core.tank_level import calculate_fill_percent


def distance_from_voltage(voltage):
    """Ajuste típico orientativo, no verifica distancia real ni detecta desconexión."""
    if type(voltage) not in (int, float) or not 0.4 <= voltage <= 2.65:
        return None
    # Recta en 1/distancia por (30 cm, 0.40 V) y (4 cm, 2.65 V).
    distance = 270 / (26 * voltage - 1.4)
    return max(4, min(30, distance))


def fill_percent(distance_cm, empty_distance_cm, full_distance_cm):
    return calculate_fill_percent(distance_cm, empty_distance_cm, full_distance_cm)
