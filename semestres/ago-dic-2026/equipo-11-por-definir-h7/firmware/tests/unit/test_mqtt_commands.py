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
# Archivo: firmware/tests/unit/test_mqtt_commands.py

"""Contratos y cortes con HAL dobles; no son evidencia sobre el prototipo."""
import json
import unittest
from core.command_service import CommandService
from core.command_supervisor import CommandSupervisor
from core.mqtt.command_subscriber import CommandSubscriber
from test_motor_driver import Clock


class Motors:
    def __init__(self):
        self.calls = []
        self.applied_throttle = (0, 0)
        self.fail = False

    def set_throttle(self, left, right):
        self.calls.append((left, right))
        self.applied_throttle = (left, right)
        if self.fail:
            raise OSError("PWM")

    def stop(self):
        self.calls.append("stop")
        self.applied_throttle = (0, 0)


class Pump:
    def __init__(self):
        self.calls = []
        self.is_on = False

    def on(self):
        self.calls.append("on")
        self.is_on = True

    def off(self):
        self.calls.append("off")
        self.is_on = False


class CommandTests(unittest.TestCase):
    def setUp(self):
        self.clock, self.motors, self.pump = Clock(), Motors(), Pump()
        self.acks = []
        self.supervisor = CommandSupervisor(self.motors, self.pump, self.clock)
        self.service = CommandService(self.supervisor, lambda _: True, True, lambda: True,
                                      emit=lambda *ack: self.acks.append(ack))
        self.supervisor.setup()
        self.supervisor.set_connected(True)
        self.motors.calls.clear()
        self.pump.calls.clear()

    def send(self, actuator="propulsion", identifier="cmd-1", **fields):
        data = dict(schema=1, command_id=identifier)
        data.update(fields)
        self.service.handle(actuator, data)
        return data

    def test_apply_deadline_and_duplicate_does_not_extend(self):
        data = self.send(left_pct=30, right_pct=70, duration_ms=500)
        self.assertEqual(self.motors.applied_throttle, (30, 70))
        self.clock.now = 499
        self.service.handle("propulsion", data)
        self.assertEqual(self.acks[-1][2], "duplicate")
        self.supervisor.update()
        self.assertEqual(self.motors.calls, [(30, 70)])
        self.clock.now = 500
        self.supervisor.update()
        self.assertEqual(self.motors.calls[-1], "stop")
        self.assertEqual(self.acks[-1], ("cmd-1", "propulsion", "completed", None))

    def test_new_motor_id_replaces_speeds_and_deadline(self):
        self.send(left_pct=30, right_pct=30, duration_ms=500)
        self.clock.now = 400
        self.send(identifier="cmd-2", left_pct=70, right_pct=20, duration_ms=500)
        self.clock.now = 500
        self.supervisor.update()
        self.assertEqual(self.motors.applied_throttle, (70, 20))
        self.clock.now = 900
        self.supervisor.update()
        self.assertEqual(self.motors.applied_throttle, (0, 0))

    def test_motor_stop_without_timer_is_immediate(self):
        self.send(left_pct=30, right_pct=30, duration_ms=1000)
        self.send(identifier="stop", left_pct=0, right_pct=0)
        self.assertEqual(self.motors.applied_throttle, (0, 0))
        self.assertEqual(self.supervisor.active, {})
        self.assertEqual(self.acks[-1][2], "completed")

    def test_invalid_motor_values_never_touch_hal(self):
        for index, fields in enumerate([
            dict(left_pct=True, right_pct=0, duration_ms=500),
            dict(left_pct=-1, right_pct=0, duration_ms=500),
            dict(left_pct=float("nan"), right_pct=0, duration_ms=500),
            dict(left_pct=float("inf"), right_pct=0, duration_ms=500),
            dict(left_pct=101, right_pct=0, duration_ms=500),
            dict(left_pct=1, right_pct=0),
            dict(left_pct=1, right_pct=0, duration_ms=True),
            dict(left_pct=1, right_pct=0, duration_ms=99),
            dict(left_pct=1, right_pct=0, duration_ms=1001),
            dict(left_pct=1, right_pct=0, duration_ms=100.0),
            dict(schema=True, left_pct=1, right_pct=1, duration_ms=500),
        ]):
            with self.subTest(fields=fields):
                self.send(identifier=str(index), **fields)
                self.assertEqual(self.acks[-1][2], "rejected")
                self.assertEqual(self.motors.calls, [])

    def test_unverified_independent_capability(self):
        self.service.independent_pwm = False
        self.send(left_pct=30, right_pct=70, duration_ms=500)
        self.assertEqual(self.acks[-1][3], "unsupported_capability")
        self.assertEqual(self.motors.calls, [])
        self.send(identifier="equal", left_pct=30, right_pct=30, duration_ms=500)
        self.assertEqual(self.motors.applied_throttle, (30, 30))

    def test_pump_busy_duplicate_off_and_max_duration(self):
        data = self.send("pump", enabled=True, duration_ms=5000)
        self.clock.now = 1000
        self.service.handle("pump", data)
        self.assertEqual(self.acks[-1][2], "duplicate")
        self.send("pump", "new-on", enabled=True, duration_ms=5000)
        self.assertEqual(self.acks[-1][3], "busy")
        self.assertEqual(self.supervisor.active["pump"][1], 5000)
        self.send("pump", "off", enabled=False)
        self.assertFalse(self.pump.is_on)
        self.assertNotIn("pump", self.supervisor.active)
        self.send("pump", "too-long", enabled=True, duration_ms=10000)
        self.assertEqual(self.acks[-1][3], "out_of_range")
        self.assertEqual(self.pump.calls.count("on"), 1)

    def test_pump_duration_expiry_and_wraparound(self):
        self.clock.now = 65500
        self.send("pump", enabled=True, duration_ms=100)
        self.clock.now += 99
        self.supervisor.update()
        self.assertTrue(self.pump.is_on)
        self.clock.now += 1
        self.supervisor.update()
        self.assertFalse(self.pump.is_on)
        self.assertEqual(self.acks[-1][2], "completed")

    def test_pump_interlock_and_invalid_off(self):
        self.service.pump_safe = lambda: False
        self.send("pump", enabled=True, duration_ms=100)
        self.assertEqual(self.acks[-1][3], "unsafe_state")
        self.send("pump", "off", enabled=False, duration_ms=100)
        self.assertEqual(self.acks[-1][3], "invalid_payload")
        self.assertEqual(self.pump.calls, [])

    def test_servo_reserved_without_any_hal_call(self):
        self.send("servo", position="closed")
        self.assertEqual(self.acks[-1][2:], ("rejected", "not_calibrated"))
        self.assertEqual(self.motors.calls + self.pump.calls, [])
        self.assertEqual(self.service.snapshot()["servo"],
                         dict(available=False, position="unknown", reason="not_calibrated"))

    def test_unavailable_disconnected_and_unknown(self):
        self.service.available = lambda _: False
        self.send(left_pct=30, right_pct=30, duration_ms=500)
        self.assertEqual(self.acks[-1][3], "actuator_unavailable")
        self.service.available = lambda _: True
        self.supervisor.set_connected(False)
        self.send(identifier="offline", left_pct=30, right_pct=30, duration_ms=500)
        self.assertEqual(self.acks[-1][3], "unsafe_state")
        self.send("other", "unknown")
        self.assertEqual(self.acks[-1][3], "unknown_command")

    def test_disconnect_cuts_both_and_reconnect_never_resumes(self):
        self.send(left_pct=30, right_pct=70, duration_ms=1000)
        self.send("pump", "pump", enabled=True, duration_ms=5000)
        self.supervisor.set_connected(False)
        self.assertEqual(self.motors.applied_throttle, (0, 0))
        self.assertFalse(self.pump.is_on)
        count = len(self.motors.calls)
        self.supervisor.set_connected(True)
        self.supervisor.update()
        self.assertEqual(len(self.motors.calls), count + 1)  # Sólo corte al reconectar.
        self.assertEqual(self.supervisor.active, {})

    def test_deadline_failure_prevents_start(self):
        self.clock.fail = True
        self.send(left_pct=30, right_pct=30, duration_ms=500)
        self.assertNotIn((30, 30), self.motors.calls)
        self.assertEqual(self.acks[-1][2:], ("failed", "internal_error"))

    def test_hal_error_cuts_all_actuators(self):
        self.send("pump", "pump", enabled=True, duration_ms=5000)
        self.motors.fail = True
        self.send(left_pct=30, right_pct=30, duration_ms=500)
        self.assertFalse(self.pump.is_on)
        self.assertEqual(self.motors.applied_throttle, (0, 0))
        self.assertEqual(self.acks[-1][2:], ("failed", "internal_error"))

    def test_stop_failure_still_attempts_other_and_retries(self):
        self.send(left_pct=30, right_pct=30, duration_ms=500)
        self.send("pump", "pump", enabled=True, duration_ms=5000)
        original = self.motors.stop
        self.motors.stop = lambda: (_ for _ in ()).throw(OSError("stop"))
        self.supervisor.set_connected(False)
        self.assertFalse(self.pump.is_on)
        self.assertIn("propulsion", self.supervisor.active)
        self.motors.stop = original
        self.supervisor.update()
        self.assertEqual(self.motors.applied_throttle, (0, 0))
        self.assertNotIn("propulsion", self.supervisor.active)

    def test_bounded_dedup_and_missing_identifier(self):
        self.service.cache_size = 2
        for identifier in ("a", "b", "c"):
            self.send("servo", identifier, position="open")
        self.assertEqual(self.service.seen, ["b", "c"])
        count = len(self.acks)
        for value in (None, "", True, "a b", "x" * 129):
            self.service.handle("pump", dict(schema=1, command_id=value, enabled=False))
        self.assertEqual(len(self.acks), count)

    def test_subscriber_rejects_bad_payload_topic_retained_and_qos(self):
        subscriber = CommandSubscriber("nautilus-01", self.service)
        topic = "nautilus/v1/nautilus-01/command/propulsion"
        data = json.dumps(dict(schema=1, command_id="cmd", left_pct=30, right_pct=30, duration_ms=500)).encode()
        for payload in (b"[1]", b"{", b"\xff", b"x" * 1025):
            subscriber.receive(topic, payload)
        subscriber.receive(topic, data, retained=True)
        subscriber.receive(topic, data, qos=0)
        subscriber.receive(topic.replace("nautilus-01", "other"), data)
        self.assertEqual(self.motors.calls, [])
        subscriber.receive(topic, data)
        self.assertEqual(self.motors.applied_throttle, (30, 30))

    def test_nan_with_reliable_id_produces_rejection(self):
        subscriber = CommandSubscriber("nautilus-01", self.service)
        subscriber.receive("nautilus/v1/nautilus-01/command/propulsion",
                           b'{"schema":1,"command_id":"nan","left_pct":NaN,"right_pct":1,"duration_ms":500}')
        self.assertEqual(self.acks[-1][2:], ("rejected", "invalid_payload"))

    def test_active_duplicate_survives_dedup_history_eviction(self):
        self.service.cache_size = 2
        data = self.send(left_pct=30, right_pct=30, duration_ms=500)
        self.send("servo", "s1", position="open")
        self.send("servo", "s2", position="open")
        self.assertNotIn("cmd-1", self.service.seen)
        self.clock.now = 400
        self.service.handle("propulsion", data)
        self.assertEqual(self.acks[-1][2], "duplicate")
        self.assertEqual(self.supervisor.active["propulsion"][1], 500)
        self.assertEqual(self.motors.calls, [(30, 30)])
