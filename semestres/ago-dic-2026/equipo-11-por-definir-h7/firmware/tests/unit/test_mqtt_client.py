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
# Archivo: firmware/tests/unit/test_mqtt_client.py

import unittest
from core.mqtt.client import MQTTClient, _packet, _string, _word
from test_motor_driver import Clock


class Socket:
    def __init__(self):
        self.incoming = []
        self.outgoing = bytearray()
        self.chunk = 4096
        self.closed = False

    def recv(self, size):
        if not self.incoming:
            raise OSError(11)
        data = self.incoming.pop(0)
        self.incoming.insert(0, data[size:]) if len(data) > size else None
        return data[:size]

    def send(self, data):
        sent = min(len(data), self.chunk)
        self.outgoing.extend(data[:sent])
        return sent

    def close(self):
        self.closed = True


class MicroPythonBytearray(bytearray):
    """Reproduce la limitación observada en el intérprete ESP32 del usuario."""
    def __delitem__(self, key):
        raise TypeError("'bytearray' object doesn't support item deletion")


class MQTTClientTests(unittest.TestCase):
    def setUp(self):
        self.clock = Clock()
        self.client = MQTTClient("127.0.0.1", 1883, "fw", "nautilus-01", "fw", "pw", self.clock)
        self.sock = Socket()
        self.client.sock = self.sock
        self.client.phase = "READY"
        self.client.last_ping = 0
        self.client.started = 0

    def test_clean_session_lwt_and_resubscription_handshake(self):
        self.client._hello()
        packet = self.client.tx.pop()
        self.assertIn(b"MQTT", packet)
        self.assertIn(b'"online":false', packet)
        # Flags: username, password, will retain, will QoS1, will, clean session.
        self.assertEqual(packet[9], 0xEE)
        self.sock.incoming = [b"\x20", b"\x02\x00\x00"]
        self.client.poll()
        self.assertEqual(self.client.phase, "SUBACK")
        self.assertIn(b"nautilus/v1/nautilus-01/command/+", self.sock.outgoing)
        self.sock.incoming = [_packet(0x90, _word(self.client.subscription_id) + b"\x01")]
        self.client.poll()
        self.assertTrue(self.client.connected)

    def test_qos_one_never_waits_for_puback(self):
        self.client.publish("test", dict(schema=1), qos=1)
        identifier = next(iter(self.client.pending))
        self.client.poll()
        self.assertTrue(self.client.pending)
        self.sock.incoming = [_packet(0x40, _word(identifier))]
        self.client.poll()
        self.assertEqual(self.client.pending, {})

    def test_incoming_fragmented_publish_ack_and_retain_metadata(self):
        received = []
        self.client.on_message = lambda *args: received.append(args)
        frame = _packet(0x33, _string("topic") + _word(7) + b'{"schema":1}')
        self.sock.incoming = [frame[:2], frame[2:5], frame[5:]]
        self.client.poll()
        self.assertEqual(received, [(b"topic", b'{"schema":1}', True, 1)])
        self.assertEqual(self.sock.outgoing, b"\x40\x02\x00\x07")

    def test_oversized_frame_rejected_before_body_arrives(self):
        self.sock.incoming = [b"\x32\xff\x7f"]
        with self.assertRaises(OSError):
            self.client.poll()
        self.assertFalse(self.client.connected)
        self.assertTrue(self.sock.closed)

    def test_eof_stops_connection(self):
        self.sock.incoming = [b""]
        with self.assertRaises(OSError):
            self.client.poll()
        self.assertFalse(self.client.connected)

    def test_puback_and_ping_timeouts(self):
        self.client.publish("test", dict(schema=1), qos=1)
        self.clock.now = 2000
        with self.assertRaises(OSError):
            self.client.poll()
        self.assertFalse(self.client.connected)

    def test_ping_requests_response_and_detects_missing_pong(self):
        self.clock.now = 15000
        self.client.poll()
        self.assertEqual(self.sock.outgoing, b"\xc0\x00")
        self.clock.now = 17000
        with self.assertRaises(OSError):
            self.client.poll()

    def test_partial_writes_preserve_packet(self):
        self.sock.chunk = 2
        self.client.publish("test", dict(schema=1))
        expected = self.client.tx[0]
        for _ in range(20):
            self.client.poll()
        self.assertEqual(bytes(self.sock.outgoing), expected)
        self.assertEqual(self.client.tx, [])

    def test_dns_hostname_disallowed_and_json_size_limited(self):
        with self.assertRaises(ValueError):
            MQTTClient("broker.local", 1883, "fw", "dev", "u", "p", self.clock)
        with self.assertRaises(ValueError):
            self.client.publish("topic", dict(value="x" * 1024))
        self.assertEqual(self.client.tx, [])

    def test_handshake_with_buffer_that_disallows_item_deletion(self):
        self.client.rx = MicroPythonBytearray()
        self.client.phase = "CONNACK"
        suback = _packet(0x90, _word(1) + b"\x01")
        self.sock.incoming = [b"\x20\x02\x00\x00" + suback[:3]]
        self.client.poll()
        self.assertEqual(self.client.phase, "SUBACK")
        self.assertEqual(self.client.rx, suback[:3])
        self.sock.incoming = [suback[3:]]
        self.client.poll()
        self.assertTrue(self.client.connected)
        self.assertEqual(self.client.rx, b"")

    def test_coalesced_publishes_keep_partial_next_frame(self):
        self.client.rx = MicroPythonBytearray()
        received = []
        self.client.on_message = lambda *args: received.append(args)
        frame = _packet(0x32, _string("topic") + _word(7) + b'{"schema":1}')
        self.sock.incoming = [frame + frame + frame[:5]]
        self.client.poll()
        self.assertEqual(len(received), 2)
        self.assertEqual(self.client.rx, frame[:5])
        self.sock.incoming = [frame[5:]]
        self.client.poll()
        self.assertEqual(len(received), 3)
        self.assertEqual(self.client.rx, b"")

    def test_timeout_reports_stage_and_broker_address(self):
        self.client.phase = "TCP"
        self.clock.now = 2000
        with self.assertRaisesRegex(OSError, r"TCP; 127.0.0.1:1883"):
            self.client.poll()
