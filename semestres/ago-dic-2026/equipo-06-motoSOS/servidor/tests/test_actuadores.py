# PROYECTO: MotoSOS
# MATERIA: Sistemas Programables
# INTEGRANTES:
# Alan Mauricio Martínez Coronado — 23240005
# Emmanuel Alejandro García Silva — 23240007
# Cristobal Guerrero Fernandez — 23240014
# OBJETIVO: Verificar actuadores mediante pruebas automatizadas.
import importlib
import os
import sys
import types
import unittest
from unittest.mock import patch


class FakePin:
    OUT = 1
    IN = 0
    PULL_UP = 2

    def __init__(self, number, mode, pull=None, value=None):
        self.number = number
        self._value = 1 if mode == self.IN and pull == self.PULL_UP else int(value or 0)

    def value(self, next_value=None):
        if next_value is not None:
            self._value = int(bool(next_value))
        return self._value


class TestActuadores(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        firmware = os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(__file__))), 'firmware')
        sys.path.insert(0, firmware)
        sys.modules['machine'] = types.SimpleNamespace(Pin=FakePin)
        cls.config = importlib.import_module('config')
        cls.Actuadores = importlib.import_module('actuadores').Actuadores

    def test_off_manual_no_es_deshabilitado_inmediatamente_por_temperatura(self):
        salida = self.Actuadores()
        salida.ajustar_ventilador(30, 100)
        self.assertTrue(salida.ventilador.value())
        self.assertTrue(salida.comando(self.config.TOP_VENTILADOR_CMD, b'OFF', 200))
        salida.ajustar_ventilador(30, 201)
        self.assertFalse(salida.ventilador.value())
        salida.ajustar_ventilador(30, 200 + self.config.VENTILADOR_MANUAL_MS)
        self.assertTrue(salida.ventilador.value())

    def test_alerta_tiene_prioridad_sobre_control_manual(self):
        salida = self.Actuadores()
        salida.activar_alerta()
        self.assertFalse(salida.comando(self.config.TOP_BUZZER_CMD, b'OFF', 1))
        self.assertTrue(salida.buzzer.value())

    def test_override_respeta_desbordamiento_ticks_micropython(self):
        modulo = 1 << 20
        reloj = sys.modules['actuadores'].time
        with (patch.object(reloj, 'ticks_add', lambda a, b: (a + b) % modulo, create=True),
              patch.object(reloj, 'ticks_diff', lambda a, b: ((a - b + modulo // 2) % modulo) - modulo // 2, create=True)):
            salida = self.Actuadores()
            salida.comando(self.config.TOP_VENTILADOR_CMD, b'OFF', modulo - 1000)
            salida.ajustar_ventilador(30, 1000)
            self.assertFalse(salida.ventilador.value())
            salida.ajustar_ventilador(30, 59000)
            self.assertTrue(salida.ventilador.value())


if __name__ == '__main__':
    unittest.main()
