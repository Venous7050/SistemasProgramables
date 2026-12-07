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
# Archivo: servidor/tests/unit/test_services.py

import json
import unittest
from nautilus_server.application.command_service import CommandService
from nautilus_server.application.telemetry_service import TelemetryService
from nautilus_server.config import Settings


class Output:
    def __init__(self):
        self.events, self.errors = [], []

    def show(self, event):
        self.events.append(event)

    def error(self, topic, reason):
        self.errors.append((topic, reason))


class Publisher:
    def __init__(self):
        self.calls = []

    def publish_command(self, *args):
        self.calls.append(args)


class ServicesTests(unittest.TestCase):
    def setUp(self):
        self.publisher, self.output = Publisher(), Output()
        self.commands = CommandService(self.publisher)
        self.telemetry = TelemetryService(self.output, self.commands)

    def receive(self, resource, data):
        return self.telemetry.receive("nautilus/v1/nautilus-01/" + resource, json.dumps(data).encode())

    def test_command_unique_ids_and_validation_before_publish(self):
        first = self.commands.send("nautilus-01", "propulsion", left_pct=30, right_pct=70, duration_ms=500)
        second = self.commands.send("nautilus-01", "pump", enabled=False)
        self.assertNotEqual(first, second)
        self.assertEqual(len(self.publisher.calls), 2)
        for fields in (dict(enabled=True, duration_ms=10000), dict(enabled=1),
                       dict(enabled=True, duration_ms=True), dict(enabled=False, duration_ms=100)):
            with self.subTest(fields=fields), self.assertRaises(ValueError):
                self.commands.send("nautilus-01", "pump", **fields)
        self.assertEqual(len(self.publisher.calls), 2)

    def test_invalid_motor_and_topic_rejected_before_publish(self):
        for value in (True, -1, float("nan"), float("inf"), 101):
            with self.assertRaises(ValueError):
                self.commands.send("nautilus-01", "propulsion", left_pct=value, right_pct=0, duration_ms=100)
        with self.assertRaises(ValueError):
            self.commands.send("+/command", "pump", enabled=False)
        self.assertEqual(self.publisher.calls, [])

    def test_ack_out_of_order_duplicate_and_missing_accepted(self):
        identifier = self.commands.send("nautilus-01", "pump", enabled=True, duration_ms=500)
        for result in ("completed", "duplicate", "applied", "accepted"):
            self.receive("ack", dict(schema=1, command_id=identifier, actuator="pump", result=result, reason=None))
        item = self.commands.history[("nautilus-01", identifier)]
        self.assertEqual(item["result"], "completed")
        self.assertEqual(item["results"], ["completed", "duplicate", "applied", "accepted"])
        self.receive("ack", dict(schema=1, command_id="unknown", actuator="pump", result="applied", reason=None))
        self.assertEqual(len(self.commands.history), 1)

    def test_sensor_event_includes_device_and_utc_received_at(self):
        event = self.receive("telemetry/ultrasonic/front", dict(schema=1, seq=0, ticks_ms=0, valid=True, distance_cm=35.7))
        self.assertEqual(event["device_id"], "nautilus-01")
        self.assertTrue(event["received_at"].endswith("+00:00"))
        self.assertEqual(event["payload"]["distance_cm"], 35.7)
        self.assertFalse(self.output.errors)

    def test_invalid_source_does_not_stop_next_message(self):
        for payload in (b"[]", b"\xff", b"{", b"x" * 1025,
                        b'{"schema":1,"online":NaN}', b'{"schema":1,"online":1e999}'):
            self.assertIsNone(self.telemetry.receive("nautilus/v1/nautilus-01/status", payload))
        self.assertIsNotNone(self.receive("status", dict(schema=1, online=True)))
        self.assertEqual(len(self.output.errors), 6)
        self.assertEqual(len(self.output.events), 1)

    def test_invalid_measurements_and_gps_reserved(self):
        for distance in (0, -1, True, float("inf"), None):
            self.assertIsNone(self.receive("telemetry/ultrasonic/front", dict(schema=1, seq=0, ticks_ms=0, valid=True, distance_cm=distance)))
        self.assertIsNone(self.receive("telemetry/gps", dict(schema=1, seq=0, ticks_ms=0, valid=True)))
        self.assertIsNotNone(self.receive("telemetry/ultrasonic/tank", dict(schema=1, seq=1, ticks_ms=20, valid=False, distance_cm=None, error="timeout")))

    def test_imu_vectors_units_and_invalid_null_contract(self):
        base = dict(schema=1, seq=1, ticks_ms=2, valid=True,
                    accel_m_s2=dict(x=0, y=0, z=9.80665), gyro_deg_s=dict(x=1, y=2, z=3))
        event = self.receive("telemetry/imu", base)
        self.assertEqual(event["payload"]["accel_m_s2"]["z"], 9.80665)
        base["valid"] = False
        base["error"] = "read_error"
        self.assertIsNone(self.receive("telemetry/imu", base))
        base["accel_m_s2"] = base["gyro_deg_s"] = None
        self.assertIsNotNone(self.receive("telemetry/imu", base))

    def test_history_bounded_and_send_failure_is_not_pending(self):
        self.commands.history_limit = 2
        for _ in range(4):
            self.commands.send("nautilus-01", "pump", enabled=False)
        self.assertEqual(len(self.commands.history), 2)
        def fail(*args):
            raise ConnectionError("offline")
        self.publisher.publish_command = fail
        with self.assertRaises(ConnectionError):
            self.commands.send("nautilus-01", "pump", enabled=False)
        self.assertLessEqual(len(self.commands.history), 2)

    def test_invalid_settings(self):
        for fields in (dict(device_id="a/+"), dict(port=0), dict(keepalive=0), dict(max_json_bytes=0)):
            with self.assertRaises(ValueError):
                Settings(**fields)

    def test_servo_bypass_commands_validate_types_and_ranges(self):
        for angle in (0, 90.5, 180):
            self.commands.send("nautilus-01", "servo", angle_deg=angle)
        self.commands.send("nautilus-01", "servo", enabled=False)
        for fields in (dict(angle_deg=True), dict(angle_deg=-1), dict(angle_deg=181),
                       dict(angle_deg=float("nan")), dict(enabled=True),
                       dict(angle_deg=90, enabled=False)):
            with self.subTest(fields=fields), self.assertRaises(ValueError):
                self.commands.send("nautilus-01", "servo", **fields)
        self.assertEqual(len(self.publisher.calls), 4)

    def test_servo_bypass_state_keeps_position_unknown(self):
        state = dict(schema=1, propulsion=dict(available=True, left_pct=0, right_pct=0),
                     pump=dict(available=True, enabled=False),
                     servo=dict(available=True, position="unknown", calibrated=False,
                                pwm_enabled=True, target_angle_deg=90))
        self.assertIsNotNone(self.receive("state/actuators", state))
        state["servo"]["position"] = "closed"
        self.assertIsNone(self.receive("state/actuators", state))
