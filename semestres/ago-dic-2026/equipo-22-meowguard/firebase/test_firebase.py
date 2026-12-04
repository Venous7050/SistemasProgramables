# MEOWGUARD — Sistemas Programables
# Integrantes: Mónica Moreno Torres (23241119) y Leonardo Gael Niño Cabrera (23240382)
# Archivo: test_firebase.py
# Objetivo: Verificar mediante pruebas automatizadas los comportamientos descritos en este módulo.

import sys as _sys, pathlib as _pl
_sys.path[:0] = [str(_pl.Path(__file__).resolve().parent), str(_pl.Path(__file__).resolve().parents[1] / 'firmware')]
import io
import json
import ssl
import threading
import types
import unittest
from unittest.mock import patch
import firebase_config
from firebase_sync import (FirebaseHTTPS, FirebaseCommandGate, FirebaseBridge,
                           firebase_read_body, firebase_sensor_payload, firebase_quote)


def config():
    return types.SimpleNamespace(**{name: getattr(firebase_config, name)
                                  for name in dir(firebase_config) if name.isupper()})


def snapshot():
    return {'front': 32.5, 'front_state': 'measured', 'ready': True,
            'battery': {'voltage': 7.8, 'percent': None, 'state': 'under_load'},
            'mode': 'manual', 'power': 55, 'motion': 's', 'state': 'manual',
            'reason': 'Detenido', 'front_limit_cm': None}


class CommandGateTests(unittest.TestCase):
    def setUp(self):
        self.gate = FirebaseCommandGate(2000)

    def arm(self):
        self.assertIsNone(self.gate.observe(None, 10000))

    def test_boot_ignores_preexisting_movement(self):
        self.assertIsNone(self.gate.observe({'direccion': 'adelante'}, 10000))
        self.assertIsNone(self.gate.observe({'direccion': 'adelante'}, 10100))
        self.assertEqual(self.gate.observe({'direccion': 'detenido'}, 10200), ('stop', None))
        self.assertEqual(self.gate.observe({'direccion': 'adelante'}, 10300), ('f', None))

    def test_spanish_directions_and_power(self):
        self.arm()
        for name, expected in (('adelante', 'f'), ('atras', 'b'), ('izquierda', 'l'),
                               ('derecha', 'r'), ('automatico', 'auto'), ('manual', 'manual')):
            self.assertEqual(self.gate.observe({'direccion': name, 'potencia': 60}, 10000), (expected, 60))

    def test_unchanged_cloud_state_does_not_renew_manual_movement(self):
        self.arm()
        self.assertEqual(self.gate.observe('adelante', 10000), ('f', None))
        self.assertIsNone(self.gate.observe('adelante', 10500))

    def test_new_ids_allow_repeating_same_direction(self):
        self.arm()
        for index in (1, 2, 3):
            self.assertEqual(self.gate.observe({'direccion': 'adelante', 'id': index}, 10000), ('f', None))
        self.assertIsNone(self.gate.observe({'direccion': 'adelante', 'id': 1}, 10000))

    def test_expired_timestamp_is_ignored(self):
        self.arm()
        self.assertIsNone(self.gate.observe({'direccion': 'adelante', 'timestamp_ms': 1000}, 10000))
        self.assertEqual(self.gate.observe({'direccion': 'adelante', 'timestamp_ms': 9900}, 10000), ('f', None))

    def test_reconnect_does_not_replay_last_direction(self):
        self.arm()
        self.gate.observe('adelante', 10000)
        self.gate.reset()
        self.assertIsNone(self.gate.observe('adelante', 11000))

    def test_bad_direction_or_power_rejected(self):
        self.arm()
        for node in ({'direccion': 'bad'}, {'direccion': 'f', 'potencia': 101},
                     {'direccion': 'f', 'id': True}, {'direccion': 'f', 'timestamp_ms': 'bad'}):
            with self.assertRaises(ValueError):
                self.gate.observe(node, 10000)

    def test_deleting_command_node_requests_stop(self):
        self.arm()
        self.gate.observe('adelante', 10000)
        self.assertEqual(self.gate.observe(None, 10100), ('stop', None))


class HttpBodyTests(unittest.TestCase):
    def test_content_length_and_fragmented_stream(self):
        class SlowStream(io.BytesIO):
            def read(self, size=-1):
                return super().read(min(size, 2))
        self.assertEqual(firebase_read_body(SlowStream(b'"adelante"'), {b'content-length': b'10'}), b'"adelante"')

    def test_chunked_json_and_trailers(self):
        stream = io.BytesIO(b'4\r\nnull\r\n0\r\nX-Test: yes\r\n\r\n')
        self.assertEqual(firebase_read_body(stream, {b'transfer-encoding': b'chunked'}), b'null')

    def test_large_or_truncated_response_rejected(self):
        with self.assertRaises(ValueError):
            firebase_read_body(io.BytesIO(), {b'content-length': b'99999'})
        with self.assertRaises(OSError):
            firebase_read_body(io.BytesIO(b'no'), {b'content-length': b'8'})
        with self.assertRaises(ValueError):
            firebase_read_body(io.BytesIO(b'10000\r\n'), {b'transfer-encoding': b'chunked'})


class RestTests(unittest.TestCase):
    def request(self, response, method='GET', token='', payload=None):
        cfg = config()
        cfg.FIREBASE_AUTH_TOKEN = token
        client = FirebaseHTTPS(cfg)
        self.assertEqual(client.context.verify_mode, ssl.CERT_REQUIRED)
        class Stream(io.BytesIO):
            def __init__(self):
                super().__init__(response)
                self.sent = bytearray()
                self.was_closed = False
            def write(self, data):
                self.sent.extend(data[:7])
                return min(7, len(data))
            def close(self):
                self.was_closed = True
                super().close()
        stream = Stream()
        raw = types.SimpleNamespace(settimeout=lambda value: None, connect=lambda address: None,
                                    close=lambda: None)
        client.context = types.SimpleNamespace(wrap_socket=lambda *args, **kwargs: stream)
        with patch('firebase_sync.socket.socket', return_value=raw), patch(
                'firebase_sync.socket.getaddrinfo', return_value=[(None, None, None, None, ('127.0.0.1', 443))]):
            try:
                result = client.request(method, 'sensores.json', payload)
                return result, bytes(stream.sent)
            finally:
                self.assertTrue(stream.was_closed)

    def test_get_and_auth_url_encoding(self):
        result, request = self.request(b'HTTP/1.1 200 OK\r\nContent-Length: 10\r\n\r\n"adelante"', token='a?&')
        self.assertEqual(result, 'adelante')
        self.assertTrue(request.startswith(b'GET /sensores.json?auth=a%3F%26 HTTP/1.1'))
        self.assertEqual(firebase_quote('abc?&'), 'abc%3F%26')

    def test_patch_uses_silent_response_and_json_body(self):
        payload = {'ultrasonico': {'distancia_cm': 20}}
        result, request = self.request(b'HTTP/1.1 204 No Content\r\n\r\n', method='PATCH', payload=payload)
        self.assertIsNone(result)
        self.assertTrue(request.startswith(b'PATCH /sensores.json?print=silent HTTP/1.1'))
        self.assertEqual(json.loads(request.split(b'\r\n\r\n', 1)[1]), payload)

    def test_permissions_error_is_reported_and_connection_closed(self):
        with self.assertRaisesRegex(OSError, '401'):
            self.request(b'HTTP/1.1 401 Unauthorized\r\nContent-Length: 0\r\n\r\n')


class BridgeTests(unittest.TestCase):
    def test_sensor_payload_uses_20cm_and_no_fake_ir_measurements(self):
        payload = firebase_sensor_payload(snapshot(), 20)
        self.assertEqual(payload['ultrasonico']['distancia_cm'], 32.5)
        self.assertEqual(payload['vehiculo']['umbral_colision_cm'], 20)
        self.assertEqual(payload['infrarrojos'], {'habilitados': False})
        self.assertEqual(payload['actualizado_ms'], {'.sv': 'timestamp'})

    def test_cycle_publishes_telemetry_and_delivers_only_new_commands(self):
        bridge = FirebaseBridge(config(), 20)
        bridge.update(True, snapshot())
        class Client:
            direction = 'detenido'
            def __init__(self):
                self.writes = []
            def request(self, method, path, payload=None):
                if method == 'GET':
                    return {'direccion': self.direction}
                self.writes.append((path, payload))
        client = Client()
        bridge._cycle(client, True)
        self.assertIsNone(bridge.poll()[1])
        self.assertEqual(client.writes[0][0], 'sensores.json')
        client.direction = 'adelante'
        bridge._cycle(client, False)
        info, pending = bridge.poll()
        self.assertEqual(info['state'], 'connected')
        self.assertEqual(pending[0], ('f', None))
        bridge._cycle(client, False)
        self.assertIsNone(bridge.poll()[1])

    def test_network_error_clears_pending_command(self):
        bridge = FirebaseBridge(config(), 20)
        bridge.pending = (('f', None), 1)
        bridge._set('error', 'timeout')
        info, command = bridge.poll()
        self.assertEqual(info['state'], 'error')
        self.assertIsNone(command)

    def test_network_wait_does_not_hold_main_loop_shared_lock(self):
        bridge = FirebaseBridge(config(), 20)
        bridge.update(True, snapshot())
        entered, release, updated = threading.Event(), threading.Event(), threading.Event()
        class Client:
            def request(self, *args):
                entered.set()
                release.wait(2)
                return None
        worker = threading.Thread(target=lambda: bridge._cycle(Client(), False), daemon=True)
        worker.start()
        self.assertTrue(entered.wait(1))
        def main_update():
            bridge.update(True, snapshot())
            bridge.poll()
            updated.set()
        updater = threading.Thread(target=main_update, daemon=True)
        updater.start()
        try:
            self.assertTrue(updated.wait(0.5))
        finally:
            release.set()
            updater.join(1)
            worker.join(1)


if __name__ == '__main__':
    unittest.main()
