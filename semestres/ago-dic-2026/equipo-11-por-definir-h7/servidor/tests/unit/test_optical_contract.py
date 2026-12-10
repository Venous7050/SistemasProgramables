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
# Archivo: servidor/tests/unit/test_optical_contract.py

import unittest
from nautilus_server.application.contracts import validate_event


class OpticalContractTest(unittest.TestCase):
    def test_optical_event(self):
        resource = 'telemetry/optical/tank'
        data = {'schema': 1, 'seq': 0, 'ticks_ms': 1, 'valid': True,
                'distance_cm': 10.0, 'voltage_v': 1.0, 'fill_percent': None}
        validate_event(resource, data)
        validate_event(resource, dict(data, valid=False, distance_cm=None, voltage_v=None,
                                      fill_percent=None, error='read_error'))
        for key, value in (('distance_cm', 31), ('voltage_v', float('nan')), ('fill_percent', 101)):
            with self.assertRaises(ValueError): validate_event(resource, dict(data, **{key: value}))
        with self.assertRaises(ValueError):
            validate_event(resource, dict(data, valid=False, distance_cm=None,
                                          voltage_v=None, fill_percent=1, error='read_error'))
