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
# Archivo: firmware/tests/unit/test_mqtt_runtime.py

import unittest
from unittest.mock import patch
import config
from app import App
from core.components import register_components
from core.mqtt.runtime import MQTTRuntime
from hal.ultrasonic import UltrasonicSensor, UltrasonicCoordinator
from test_motor_driver import Clock
from test_ultrasonic import ReadingDriver
from test_mqtt_commands import Motors, Pump


class ComponentMotors(Motors):
    def setup(self):
        self.stop()

    def update(self):
        pass

    def shutdown(self):
        self.stop()


class ComponentPump(Pump):
    def setup(self):
        self.off()

    def update(self):
        pass

    def shutdown(self):
        self.off()


class Client:
    connected = True
    phase = "READY"

    def __init__(self):
        self.messages = []
        self.fail = False

    def publish(self, *args, **kwargs):
        if self.fail:
            raise OSError("network")
        self.messages.append((args, kwargs))

    def poll(self):
        if self.fail:
            self.close()
            raise OSError("network")

    def close(self):
        self.connected = False
        self.phase = "DISCONNECTED"

    def connect(self):
        self.connected = True
        self.phase = "READY"


class Wifi:
    online = True

    def isconnected(self):
        return self.online


class RuntimeTests(unittest.TestCase):
    def setUp(self):
        self.clock, self.client, self.wifi = Clock(), Client(), Wifi()

    def runtime(self, **parts):
        runtime = MQTTRuntime(client=self.client, wifi=self.wifi, clock=self.clock, **parts)
        runtime.setup()
        self.addCleanup(runtime.shutdown)
        runtime.update()
        return runtime

    def test_default_state_unavailable_and_no_servo_construction(self):
        runtime = self.runtime()
        state = runtime.service.snapshot()
        self.assertFalse(state["propulsion"]["available"])
        self.assertFalse(state["pump"]["available"])
        self.assertEqual(state["servo"]["position"], "unknown")
        with patch.object(config, "MQTT_ENABLED", True), \
            patch.object(config, "SERVO_ENABLED", True), \
            patch.object(config, "SERVO_CALIBRATION_BYPASS", False), \
            patch("core.components.create_servo") as servo:

            app = App(0)
            result = register_components(app)

            self.assertIsInstance(result, MQTTRuntime)
            servo.assert_not_called()

    def test_partial_sensor_init_does_not_stop_other_ultrasonic(self):
        def broken(*args, **kwargs):
            raise OSError("missing sensor")
        front = UltrasonicSensor(19, 34, clock=self.clock, driver_factory=broken)
        tank = UltrasonicSensor(23, 35, clock=self.clock,
                                driver_factory=lambda *args, **kwargs: ReadingDriver([12, 13]))
        group = UltrasonicCoordinator(front, tank, clock=self.clock)
        runtime = self.runtime(ultrasonics=group)
        self.assertFalse(front.is_initialized)
        self.assertTrue(tank.is_initialized)
        self.assertEqual(tank.measurement_count, 1)
        topics = [args[0] for args, _ in self.client.messages]
        self.assertIn("nautilus/v1/nautilus-01/telemetry/ultrasonic/tank", topics)
        self.assertNotIn("nautilus/v1/nautilus-01/telemetry/ultrasonic/front", topics)

    def test_failed_actuator_init_is_not_available_while_network_runs(self):
        motors = ComponentMotors()
        motors.setup = lambda: (_ for _ in ()).throw(OSError("init"))
        with patch.object(config, "MOTOR_REMOTE_AUTHORIZED", True):
            runtime = self.runtime(motors=motors)
            self.assertFalse(runtime.service.snapshot()["propulsion"]["available"])
            runtime.service.handle("propulsion", dict(schema=1, command_id="cmd", left_pct=30, right_pct=30, duration_ms=500))
            self.assertEqual(motors.applied_throttle, (0, 0))
            self.assertTrue(runtime.supervisor.connected)

    def test_wifi_loss_and_transport_failure_stop_outputs_before_reconnect(self):
        motors, pump = ComponentMotors(), ComponentPump()
        with patch.object(config, "MOTOR_REMOTE_AUTHORIZED", True), patch.object(config, "PUMP_REMOTE_AUTHORIZED", True):
            runtime = self.runtime(motors=motors, pump=pump)
            runtime.service.handle("propulsion", dict(schema=1, command_id="cmd", left_pct=30, right_pct=30, duration_ms=500))
            runtime.service.handle("pump", dict(schema=1, command_id="pump", enabled=True, duration_ms=5000))
            self.wifi.online = False
            runtime.update()
            self.assertEqual(motors.applied_throttle, (0, 0))
            self.assertFalse(pump.is_on)
            self.assertFalse(self.client.connected)

    def test_ack_network_failure_before_apply_prevents_movement(self):
        motors = ComponentMotors()
        with patch.object(config, "MOTOR_REMOTE_AUTHORIZED", True):
            runtime = self.runtime(motors=motors)
            self.client.fail = True
            runtime.service.handle("propulsion", dict(schema=1, command_id="cmd", left_pct=30, right_pct=30, duration_ms=500))
            self.assertEqual(motors.applied_throttle, (0, 0))
            self.assertNotIn((30, 30), motors.calls)

    def test_uncommanded_output_change_is_published(self):
        motors = ComponentMotors()
        with patch.object(config, "MOTOR_REMOTE_AUTHORIZED", True):
            runtime = self.runtime(motors=motors)
            runtime.service.handle("propulsion", dict(schema=1, command_id="cmd", left_pct=30, right_pct=30, duration_ms=500))
            runtime.update()
            motors.stop()  # Corte de respaldo HAL, fuera del supervisor.
            runtime.update()
            states = [args[1] for args, _ in self.client.messages if args[0].endswith("state/actuators")]
            self.assertEqual(states[-1]["propulsion"]["left_pct"], 0)
