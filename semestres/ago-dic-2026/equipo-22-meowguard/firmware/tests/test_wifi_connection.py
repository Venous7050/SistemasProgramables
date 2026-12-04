# MEOWGUARD — Sistemas Programables
# Integrantes: Mónica Moreno Torres (23241119) y Leonardo Gael Niño Cabrera (23240382)
# Archivo: test_wifi_connection.py
# Objetivo: Verificar mediante pruebas automatizadas los comportamientos descritos en este módulo.

import sys as _sys, pathlib as _pl
_sys.path[:0] = [str(_pl.Path(__file__).resolve().parents[1]), str(_pl.Path(__file__).resolve().parents[2] / 'firebase')]
import types
import unittest
from wifi_connection import StationConnection, get_station_connection, WIFI_RETRY_MS, WIFI_CONNECT_TIMEOUT_MS


class Station:
    def __init__(self):
        self.connected = False
        self.status_value = 1
        self.connect_error = None
        self.activation_error = None
        self.connect_calls = 0
        self.active_calls = []
        self.disconnects = 0
    def isconnected(self):
        return self.connected
    def active(self, value):
        self.active_calls.append(value)
        if value and self.activation_error:
            raise self.activation_error
    def config(self, **kwargs):
        pass
    def connect(self, ssid, password):
        self.connect_calls += 1
        if self.connect_error:
            raise self.connect_error
    def disconnect(self):
        self.disconnects += 1
    def status(self):
        return self.status_value
    def ifconfig(self):
        return ('192.168.1.50', '', '', '')


class WifiConnectionTests(unittest.TestCase):
    def setUp(self):
        self.station = Station()
        self.network = types.SimpleNamespace(STA_IF=0, STAT_WRONG_PASSWORD=-3,
            STAT_NO_AP_FOUND=-2, STAT_CONNECT_FAIL=-1, WLAN=lambda interface: self.station)
        self.config = types.SimpleNamespace(WIFI_SSID='test-network', WIFI_PASSWORD='test-password')
        self.connection = StationConnection(self.network, self.config)

    def test_internal_state_error_has_cooldown_even_when_connect_raises(self):
        self.station.connect_error = OSError('Wifi Internal State Error')
        info = self.connection.poll(0)
        self.assertEqual(info['state'], 'wifi_error')
        for now in (100, 500, 1000, WIFI_RETRY_MS - 1):
            self.connection.poll(now)
        self.assertEqual(self.station.connect_calls, 1)
        self.station.connect_error = None
        self.connection.poll(WIFI_RETRY_MS)
        self.assertEqual(self.station.connect_calls, 2)
        self.assertIn(False, self.station.active_calls)

    def test_pending_connection_is_not_restarted_every_poll(self):
        self.connection.poll(0)
        for now in range(100, WIFI_CONNECT_TIMEOUT_MS, 100):
            self.connection.poll(now)
        self.assertEqual(self.station.connect_calls, 1)
        self.assertEqual(self.station.disconnects, 1)

    def test_timeout_waits_full_cooldown_before_retry(self):
        self.connection.poll(0)
        self.assertEqual(self.connection.poll(WIFI_CONNECT_TIMEOUT_MS)['state'], 'wifi_error')
        self.connection.poll(WIFI_CONNECT_TIMEOUT_MS + WIFI_RETRY_MS - 1)
        self.assertEqual(self.station.connect_calls, 1)
        self.connection.poll(WIFI_CONNECT_TIMEOUT_MS + WIFI_RETRY_MS)
        self.assertEqual(self.station.connect_calls, 2)

    def test_wrong_password_is_reported_without_rapid_retries(self):
        self.connection.poll(0)
        self.station.status_value = -3
        info = self.connection.poll(100)
        self.assertIn('incorrecta', info['error'])
        self.connection.poll(200)
        self.assertEqual(self.station.connect_calls, 1)

    def test_existing_connection_is_reused_without_disconnect(self):
        self.station.connected = True
        info = self.connection.poll(0)
        self.assertTrue(info['connected'])
        self.assertEqual(self.station.connect_calls, 0)
        self.assertEqual(self.station.disconnects, 0)

    def test_wifi_activation_memory_failure_does_not_flood_retries(self):
        self.station.activation_error = OSError('WiFi Out of Memory')
        info = self.connection.poll(0)
        self.assertIn('Out of Memory', info['error'])
        self.connection.poll(100)
        self.assertEqual(len(self.station.active_calls), 1)
        self.station.activation_error = None
        self.connection.poll(WIFI_RETRY_MS)
        self.assertEqual(self.station.connect_calls, 1)

    def test_boot_connection_manager_is_reused_by_application(self):
        first = get_station_connection(self.network, self.config)
        first.poll(0)
        second = get_station_connection(self.network, self.config)
        self.assertIs(first, second)
        second.poll(100)
        self.assertEqual(self.station.connect_calls, 1)

    def test_lost_connection_is_not_reported_as_still_connected(self):
        self.station.connected = True
        self.assertTrue(self.connection.poll(0)['connected'])
        self.station.connected = False
        info = self.connection.poll(100)
        self.assertFalse(info['connected'])
        self.assertEqual(self.station.connect_calls, 1)


if __name__ == '__main__':
    unittest.main()
