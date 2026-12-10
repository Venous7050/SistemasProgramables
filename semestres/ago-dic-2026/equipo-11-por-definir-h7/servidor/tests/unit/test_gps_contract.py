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
# Archivo: servidor/tests/unit/test_gps_contract.py

import unittest
from nautilus_server.application.contracts import validate_event


class GPSContractTest(unittest.TestCase):
    def test_valid_and_no_fix(self):
        base = {'schema': 1, 'seq': 0, 'ticks_ms': 42}
        validate_event('telemetry/gps', dict(base, valid=True, fix=True,
                                           latitude_deg=-19.2, longitude_deg=-99.1))
        validate_event('telemetry/gps', dict(base, valid=False, fix=False,
                                           latitude_deg=None, longitude_deg=None, error='no_fix'))
        for changes in ({'latitude_deg': 91}, {'fix': False}, {'longitude_deg': float('nan')}):
            data = dict(base, valid=True, fix=True, latitude_deg=1, longitude_deg=2)
            data.update(changes)
            with self.assertRaises(ValueError): validate_event('telemetry/gps', data)
        with self.assertRaises(ValueError):
            validate_event('telemetry/gps', dict(base, valid=False, fix=False,
                                                latitude_deg=1, longitude_deg=None, error='no_fix'))
