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
# Archivo: firmware/tests/unit/test_servo_bypass.py

"""Bypass manual de calibración: HAL real sobre PWM de prueba, sin GPIO físico."""
import json
import unittest
from unittest.mock import patch
import config
from app import App
from core.components import register_components
from core.mqtt.runtime import MQTTRuntime
from hal.servo import Servo
from test_servo import Pin, PWM
from test_motor_driver import Clock
from test_mqtt_runtime import Client, Wifi, ComponentMotors, ComponentPump


class ServoBypassTests(unittest.TestCase):
    def setUp(self):
        settings = patch.multiple(config, SERVO_CALIBRATION_BYPASS=True,
                                  SERVO_REMOTE_AUTHORIZED=True, SERVO_ENABLED=True,
                                  MOTOR_REMOTE_AUTHORIZED=True, PUMP_REMOTE_AUTHORIZED=True)
        settings.start()
        self.addCleanup(settings.stop)
        self.clock, self.client, self.wifi = Clock(), Client(), Wifi()
        self.pwms = []
        def pwm(pin, **kwargs):
            item = PWM(pin, **kwargs)
            self.pwms.append(item)
            return item
        self.servo = Servo(18, pin_factory=Pin, pwm_factory=pwm)
        self.motors, self.pump = ComponentMotors(), ComponentPump()
        self.runtime = MQTTRuntime(self.motors, self.pump, client=self.client,
                                   wifi=self.wifi, clock=self.clock, servo=self.servo)
        self.runtime.setup()
        self.addCleanup(self.runtime.shutdown)
        self.runtime.update()
        self.acks = []
        self.runtime.service.emit = lambda *ack: self.acks.append(ack)

    def send(self, identifier="angle", **fields):
        self.runtime.service.handle("servo", dict(schema=1, command_id=identifier, **fields))

    def test_startup_no_position_pulses_and_truthful_state(self):
        self.assertEqual(self.pwms[0].pulses, [])
        self.assertFalse(self.servo.pwm_enabled)
        state = self.runtime.service.snapshot()["servo"]
        self.assertTrue(state["available"])
        self.assertFalse(state["calibrated"])
        self.assertEqual(state["position"], "unknown")
        self.assertIsNone(state["target_angle_deg"])

    def test_angle_applied_without_calibration_then_release_and_reapply(self):
        self.send(angle_deg=90)
        self.assertEqual(self.servo.target_angle, 90)
        self.assertTrue(self.servo.pwm_enabled)
        self.assertEqual(self.acks[-1][2], "applied")
        self.assertEqual(self.pwms[0].pulses, [1500000])
        self.send("off", enabled=False)
        self.assertFalse(self.servo.pwm_enabled)
        self.assertTrue(self.servo.is_initialized)
        self.assertEqual(self.acks[-1][2], "completed")
        self.send("again", angle_deg=90)
        self.assertEqual(self.pwms[0].pulses, [1500000, 1500000])

    def test_duplicates_and_invalid_values_do_not_actuate(self):
        for index, fields in enumerate((dict(angle_deg=True), dict(angle_deg=-1),
                dict(angle_deg=181), dict(angle_deg=float("nan")), dict(angle_deg=float("inf")),
                dict(enabled=True), dict(angle_deg=90, enabled=False), dict(position="closed"))):
            self.send(str(index), **fields)
            self.assertEqual(self.acks[-1][2], "rejected")
        self.assertEqual(self.pwms[0].pulses, [])
        self.send(angle_deg=75)
        self.send(angle_deg=120)
        self.assertEqual(self.acks[-1][2], "duplicate")
        self.assertEqual(self.servo.target_angle, 75)
        self.assertEqual(len(self.pwms[0].pulses), 1)

    def test_disable_bypass_or_remote_permission_blocks_actuation(self):
        self.runtime.service.servo_bypass = False
        self.send(angle_deg=90)
        self.assertEqual(self.acks[-1][2:], ("rejected", "not_calibrated"))
        self.runtime.service.servo_bypass = True
        with patch.object(config, "SERVO_REMOTE_AUTHORIZED", False):
            self.send("unauthorized", angle_deg=90)
            self.assertEqual(self.acks[-1][2:], ("rejected", "actuator_unavailable"))
        self.assertEqual(self.pwms[0].pulses, [])

    def test_disconnect_releases_without_commanding_an_angle_or_resuming(self):
        self.send(angle_deg=90)
        self.wifi.online = False
        self.runtime.update()
        self.assertFalse(self.servo.pwm_enabled)
        self.assertEqual(self.servo.target_angle, 90)
        self.assertEqual(len(self.pwms[0].pulses), 1)
        self.wifi.online = True
        self.runtime.update()
        self.assertTrue(self.runtime.supervisor.connected)
        self.assertFalse(self.servo.pwm_enabled)
        self.assertEqual(len(self.pwms[0].pulses), 1)

    def test_shutdown_drops_queued_commands_and_releases_pwm(self):
        self.send(angle_deg=45)
        payload = json.dumps(dict(schema=1, command_id="late", angle_deg=90)).encode()
        self.client.poll = lambda: self.runtime._receive("nautilus/v1/nautilus-01/command/servo", payload)
        self.runtime.shutdown()
        self.assertFalse(self.servo.pwm_enabled)
        self.assertEqual(self.servo.target_angle, 45)
        self.assertEqual(len(self.pwms[0].pulses), 1)

    def test_pwm_failure_stops_other_outputs_and_blocks_commands(self):
        self.runtime.service.handle("propulsion", dict(schema=1, command_id="m", left_pct=30, right_pct=30, duration_ms=500))
        self.runtime.service.handle("pump", dict(schema=1, command_id="p", enabled=True, duration_ms=5000))
        self.pwms[0].fail_write = True
        self.send(angle_deg=90)
        self.assertEqual(self.acks[-1][2:], ("failed", "internal_error"))
        self.assertEqual(self.motors.applied_throttle, (0, 0))
        self.assertFalse(self.pump.is_on)
        self.assertFalse(self.runtime.available("servo"))

    def test_remote_composition_includes_servo_only_with_bypass(self):
        with patch.object(config, "MQTT_ENABLED", True), patch.object(config, "MOTORS_ENABLED", True), patch.object(config, "PUMP_ENABLED", True), patch("core.components.create_motor_driver", return_value=self.motors), patch("hal.pump_relay.PumpRelay", return_value=self.pump), patch("core.components.create_servo", return_value=self.servo) as factory:
            runtime = register_components(App(0))
            self.assertIs(runtime.servo, self.servo)
            factory.assert_called_once()
            factory.reset_mock()
            with patch.object(config, "SERVO_CALIBRATION_BYPASS", False):
                runtime = register_components(App(0))
                self.assertIsNone(runtime.servo)
                factory.assert_not_called()
