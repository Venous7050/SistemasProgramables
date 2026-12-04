# MEOWGUARD — Sistemas Programables
# Integrantes: Mónica Moreno Torres (23241119) y Leonardo Gael Niño Cabrera (23240382)
# Archivo: test_light_loader.py
# Objetivo: Verificar mediante pruebas automatizadas los comportamientos descritos en este módulo.

import sys as _sys, pathlib as _pl
_sys.path[:0] = [str(_pl.Path(__file__).resolve().parents[1]), str(_pl.Path(__file__).resolve().parents[2] / 'firebase')]
import pathlib
import runpy
import sys
import types
import unittest
from unittest.mock import patch
import wifi_connection


class LightLoaderTests(unittest.TestCase):
    def test_small_loader_applies_top_wifi_config_before_starting_app(self):
        path = pathlib.Path(__file__).resolve().parents[1] / 'firmware_ligero' / 'main.py'
        pins, started = [], []
        class Pin:
            OUT = 1
            def __init__(self, number, mode, value):
                pins.append((number, value))
        config = types.ModuleType('firebase_config')
        config.FIREBASE_ENABLED = True
        app = types.ModuleType('app')
        app.run = lambda: started.append(config.WIFI_SSID)
        gc = types.SimpleNamespace(collect=lambda: None, mem_free=lambda: 50000)
        class AccessPoint:
            enabled = False
            def active(self, value=None):
                if value is not None:
                    self.enabled = value
                return self.enabled
            def config(self, **kwargs):
                pass
        ap = AccessPoint()
        network = types.SimpleNamespace(AP_IF=1, STA_IF=0, AUTH_WPA_WPA2_PSK=3,
                                        WLAN=lambda interface: ap)
        def start_app():
            self.assertTrue(ap.enabled)
            started.append(config.WIFI_SSID)
        app.run = start_app
        with patch.dict(sys.modules, {'machine': types.SimpleNamespace(Pin=Pin),
                                     'firebase_config': config, 'app': app, 'gc': gc,
                                     'network': network}):
            runpy.run_path(str(path))
        self.assertEqual(pins, [(13, 0), (33, 0), (27, 0), (32, 0)])
        self.assertEqual(started, ['NOMBRE_DE_TU_RED_WIFI'])
        self.assertTrue(config.FIREBASE_URL.startswith('https://'))


if __name__ == '__main__':
    unittest.main()
