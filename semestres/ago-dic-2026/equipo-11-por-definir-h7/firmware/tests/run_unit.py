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
# Archivo: firmware/tests/run_unit.py

"""Regresión CPython con perfil aislado de la configuración física del usuario."""
from pathlib import Path
import sys
import unittest
from unittest.mock import patch


def main():
    firmware = Path(__file__).resolve().parents[1]
    sys.path.insert(0, str(firmware))
    import config
    # Sólo RAM: los tests de MQTT/bypass activan explícitamente sus propios flags.
    profile = {name: False for name in (
        "MQTT_ENABLED", "MOTORS_ENABLED", "PUMP_ENABLED", "SERVO_ENABLED",
        "MOTOR_REMOTE_AUTHORIZED", "PUMP_REMOTE_AUTHORIZED",
        "SERVO_CALIBRATION_BYPASS", "SERVO_REMOTE_AUTHORIZED", "GPS_ENABLED",
        "OPTICAL_LEVEL_ENABLED", "ULTRASONIC_TANK_ENABLED")}
    with patch.multiple(config, **profile):
        suite = unittest.defaultTestLoader.discover(str(firmware / "tests" / "unit"))
        result = unittest.TextTestRunner(verbosity=1).run(suite)
    return 0 if result.wasSuccessful() else 1


if __name__ == "__main__":
    raise SystemExit(main())
