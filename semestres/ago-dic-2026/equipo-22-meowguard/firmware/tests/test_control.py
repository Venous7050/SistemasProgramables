# MEOWGUARD — Sistemas Programables
# Integrantes: Mónica Moreno Torres (23241119) y Leonardo Gael Niño Cabrera (23240382)
# Archivo: test_control.py
# Objetivo: Verificar mediante pruebas automatizadas los comportamientos descritos en este módulo.

import sys as _sys, pathlib as _pl
_sys.path[:0] = [str(_pl.Path(__file__).resolve().parents[1]), str(_pl.Path(__file__).resolve().parents[2] / 'firebase')]
import unittest
from control import Control, COMMAND_TIMEOUT_MS, parse_power


class ControlTests(unittest.TestCase):
    def setUp(self):
        self.control = Control(lambda a, b: a - b)

    def test_bad_power_cannot_partly_apply_motion(self):
        for power in (-1, 101, 'nan', '1.5', 4.5, True):
            with self.assertRaises(ValueError):
                self.control.apply('f', 10, 'mqtt', power)
            self.assertEqual(self.control.command, 's')

    def test_manual_movement_expires_and_can_be_renewed(self):
        self.control.apply('f', 0, 'mqtt')
        self.assertFalse(self.control.expired(COMMAND_TIMEOUT_MS))
        self.assertTrue(self.control.expired(COMMAND_TIMEOUT_MS + 1))
        self.control.apply('f', 500, 'mqtt')
        self.assertFalse(self.control.expired(700))

    def test_power_only_does_not_renew_movement(self):
        self.control.apply('f', 0, 'mqtt')
        self.control.apply(None, 600, 'web', 70)
        self.assertTrue(self.control.expired(700))
        self.assertEqual(self.control.source, 'mqtt')

    def test_zero_power_stops_and_raising_does_not_restart(self):
        self.control.apply('auto', 0, 'mqtt')
        self.control.apply(None, 10, 'web', 0)
        self.assertEqual((self.control.mode, self.control.command), ('manual', 's'))
        self.control.apply(None, 20, 'web', 55)
        self.assertEqual(self.control.command, 's')

    def test_repeated_mqtt_auto_does_not_restart_escape(self):
        self.assertTrue(self.control.apply('auto', 0, 'mqtt'))
        self.assertFalse(self.control.apply('auto', 200, 'mqtt'))
        self.assertFalse(self.control.expired(2000))

    def test_web_auto_allows_explicit_fault_reset(self):
        self.assertTrue(self.control.apply('auto', 0, 'web'))
        self.assertTrue(self.control.apply('auto', 200, 'web'))

    def test_web_stop_overrides_mqtt_and_clears_motion(self):
        self.control.apply('f', 0, 'mqtt')
        self.control.apply('stop', 10, 'web')
        self.assertEqual((self.control.mode, self.control.command, self.control.source), ('manual', 's', 'web'))

    def test_unknown_command_does_not_change_power(self):
        old = self.control.power
        with self.assertRaises(ValueError):
            self.control.apply('bad', 0, 'mqtt', 100)
        self.assertEqual(self.control.power, old)

    def test_power_scaling_and_bounds(self):
        self.control.apply(None, 0, power=60)
        self.assertEqual(self.control.scale(45), 45)
        self.control.apply(None, 0, power=30)
        self.assertEqual(self.control.scale(60), 30)
        self.control.apply(None, 0, power=100)
        self.assertLessEqual(self.control.scale(100), 100)
        self.assertEqual(parse_power('55'), 55)


if __name__ == '__main__':
    unittest.main()
