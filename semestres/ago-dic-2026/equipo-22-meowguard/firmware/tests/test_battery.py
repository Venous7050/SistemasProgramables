# MEOWGUARD — Sistemas Programables
# Integrantes: Mónica Moreno Torres (23241119) y Leonardo Gael Niño Cabrera (23240382)
# Archivo: test_battery.py
# Objetivo: Verificar mediante pruebas automatizadas los comportamientos descritos en este módulo.

import sys as _sys, pathlib as _pl
_sys.path[:0] = [str(_pl.Path(__file__).resolve().parents[1]), str(_pl.Path(__file__).resolve().parents[2] / 'firebase')]
import unittest
import battery


class BatteryTests(unittest.TestCase):
    def test_divider_conversion(self):
        for voltage in (6.6, 7.8, 8.0, 8.4):
            microvolts = voltage * 1000000 * 22000 / 122000
            self.assertEqual(battery.voltage_from_uv(microvolts), voltage)

    def test_disconnected_or_saturated_reading_is_not_a_percentage(self):
        for reading in (None, 0, 2400000, 3300000, 300000):
            with self.assertRaises(ValueError):
                battery.voltage_from_uv(reading)

    def test_level_estimate_and_clamping(self):
        self.assertIsNone(battery.voltage_level_percent(None))
        self.assertEqual(battery.voltage_level_percent(6.6), 0)
        self.assertEqual(battery.voltage_level_percent(7.5), 50)
        self.assertEqual(battery.voltage_level_percent(8.4), 100)
        self.assertEqual(battery.voltage_level_percent(6.0), 0)
        self.assertEqual(battery.voltage_level_percent(8.6), 100)


if __name__ == '__main__':
    unittest.main()
