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
# Archivo: servidor/tests/integration/test_mqtt_roundtrip.py

"""Broker real, HAL dobles. Nunca accede a GPIO ni afirma validación física."""
import getpass
import importlib.util
import json
from pathlib import Path
import shutil
import socket
import subprocess
import sys
import tempfile
import time
import unittest
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / "firmware"))
sys.path.insert(0, str(ROOT / "servidor"))


class Clock:
    PERIOD = 1 << 30

    def ticks_ms(self):
        return int(time.monotonic() * 1000) % self.PERIOD

    def ticks_add(self, value, delta):
        return (value + delta) % self.PERIOD

    def ticks_diff(self, a, b):
        half = self.PERIOD // 2
        return (a - b + half) % self.PERIOD - half


class Motors:
    def __init__(self):
        self.applied_throttle = (0, 0)
        self.applied_count = 0

    def setup(self):
        self.stop()

    def set_throttle(self, left, right):
        self.applied_throttle = (left, right)
        self.applied_count += 1

    def stop(self):
        self.applied_throttle = (0, 0)

    def update(self):
        pass

    def shutdown(self):
        self.stop()


class Pump:
    is_on = False

    def setup(self):
        self.off()

    def on(self):
        self.is_on = True

    def off(self):
        self.is_on = False

    def update(self):
        pass

    def shutdown(self):
        self.off()


class Servo:
    def __init__(self):
        self.target_angle = None
        self.pwm_enabled = False
        self.calls = []

    def setup(self):
        self.release()

    def set_angle(self, angle):
        self.target_angle = angle
        self.pwm_enabled = True
        self.calls.append(angle)

    def release(self):
        self.pwm_enabled = False

    def update(self):
        pass

    def shutdown(self):
        self.release()


class Output:
    def __init__(self):
        self.events, self.errors = [], []

    def show(self, event):
        self.events.append(event)

    def error(self, topic, reason):
        self.errors.append((topic, reason))


class Wifi:
    online = True

    def isconnected(self):
        return self.online


MOSQUITTO = shutil.which("mosquitto") or ("/usr/sbin/mosquitto" if Path("/usr/sbin/mosquitto").exists() else None)
PAHO = importlib.util.find_spec("paho") is not None


@unittest.skipUnless(MOSQUITTO and PAHO and shutil.which("mosquitto_passwd"), "Requiere Mosquitto y paho-mqtt")
class RoundtripTests(unittest.TestCase):
    def setUp(self):
        import config
        from nautilus_server.bootstrap import build
        from nautilus_server.config import Settings
        from core.mqtt.client import MQTTClient
        from core.mqtt.runtime import MQTTRuntime
        self.temp = tempfile.TemporaryDirectory(prefix="nautilus-mqtt-")
        self.addCleanup(self.temp.cleanup)
        directory = Path(self.temp.name)
        directory.chmod(0o755)
        with socket.socket() as sock:
            sock.bind(("127.0.0.1", 0))
            self.port = sock.getsockname()[1]
        passwords = directory / "passwords"
        for index, user in enumerate(("nautilus-fw-01", "nautilus-console-01")):
            subprocess.run(["mosquitto_passwd", "-b"] + (["-c"] if index == 0 else [])
                           + [str(passwords), user, "test-only"], check=True)
        passwords.chmod(0o644)
        conf = directory / "mosquitto.conf"
        conf.write_text(f"listener {self.port} 127.0.0.1\nallow_anonymous false\npassword_file {passwords}\nacl_file {ROOT / 'infra/mosquitto/acl'}\nuser {getpass.getuser()}\npersistence false\n")
        self.conf = conf
        self.log = open(directory / "broker.log", "w+")
        self.addCleanup(self.log.close)
        self.broker = subprocess.Popen([MOSQUITTO, "-c", str(conf)], stdout=self.log, stderr=subprocess.STDOUT)
        self.addCleanup(self.stop_broker)
        deadline = time.monotonic() + 3
        while time.monotonic() < deadline:
            try:
                with socket.create_connection(("127.0.0.1", self.port), 0.1):
                    break
            except OSError:
                time.sleep(0.01)
        else:
            self.log.seek(0)
            self.fail(self.log.read())
        self.output = Output()
        self.server = build(Settings(port=self.port, user="nautilus-console-01", password="test-only", keepalive=2), self.output)
        self.server.transport.start()
        self.addCleanup(self.server.transport.stop)
        self.motors, self.pump, self.wifi = Motors(), Pump(), Wifi()
        self.clock = Clock()
        client = MQTTClient("127.0.0.1", self.port, "nautilus-fw-01", "nautilus-01",
                            "nautilus-fw-01", "test-only", self.clock, keepalive=2)
        for name in ("MOTOR_REMOTE_AUTHORIZED", "MOTOR_INDEPENDENT_PWM_VERIFIED", "PUMP_REMOTE_AUTHORIZED", "SERVO_REMOTE_AUTHORIZED", "SERVO_CALIBRATION_BYPASS"):
            patcher = patch.object(config, name, True)
            patcher.start()
            self.addCleanup(patcher.stop)
        self.servo = Servo()
        self.runtime = MQTTRuntime(self.motors, self.pump, client=client, wifi=self.wifi, clock=self.clock, servo=self.servo)
        self.runtime.setup()
        self.addCleanup(self.runtime.shutdown)
        self.until(lambda: client.connected and self.server.transport.connected.is_set())
        self.until(lambda: any(event["resource"] == "state/actuators" for event in self.output.events))

    def stop_broker(self):
        if self.broker.poll() is None:
            self.broker.terminate()
            self.broker.wait(timeout=3)

    def until(self, condition, timeout=4):
        end = time.monotonic() + timeout
        while time.monotonic() < end:
            self.runtime.update()
            if condition():
                return
            time.sleep(0.005)
        self.fail("Tiempo de espera agotado: " + str(self.output.errors))

    def ack(self, identifier, result):
        return any(event["resource"] == "ack" and event["payload"]["command_id"] == identifier
                   and event["payload"]["result"] == result for event in self.output.events)

    def test_commands_deadlines_duplicate_servo_and_telemetry(self):
        identifier = self.server.commands.send("nautilus-01", "propulsion", left_pct=30, right_pct=70, duration_ms=500)
        self.until(lambda: self.ack(identifier, "applied"))
        self.assertEqual(self.motors.applied_throttle, (30, 70))
        command = self.server.commands.history[("nautilus-01", identifier)]["command"]
        from nautilus_server.adapters.mqtt.command_publisher import MQTTCommandPublisher
        MQTTCommandPublisher(self.server.transport).publish_command("nautilus-01", "propulsion", command)
        self.until(lambda: self.ack(identifier, "duplicate"))
        self.until(lambda: self.ack(identifier, "completed"))
        self.assertEqual(self.motors.applied_count, 1)
        self.assertEqual(self.motors.applied_throttle, (0, 0))
        pump = self.server.commands.send("nautilus-01", "pump", enabled=True, duration_ms=500)
        self.until(lambda: self.ack(pump, "applied"))
        busy = self.server.commands.send("nautilus-01", "pump", enabled=True, duration_ms=500)
        self.until(lambda: self.ack(busy, "rejected"))
        self.assertEqual(self.server.commands.history[("nautilus-01", busy)]["acks"][-1]["reason"], "busy")
        self.until(lambda: self.ack(pump, "completed"))
        self.assertFalse(self.pump.is_on)
        servo = self.server.commands.send("nautilus-01", "servo", position="closed")
        self.until(lambda: self.ack(servo, "rejected"))
        self.assertEqual(self.server.commands.history[("nautilus-01", servo)]["acks"][-1]["reason"], "not_calibrated")
        self.runtime.publish("telemetry/imu", dict(schema=1, seq=0, ticks_ms=1, valid=False,
            accel_m_s2=None, gyro_deg_s=None, error="read_error"), qos=0)
        self.until(lambda: any(event["resource"] == "telemetry/imu" for event in self.output.events))
        self.assertEqual(self.output.errors, [])

    def test_wifi_loss_stops_both_lwt_offline_and_reconnect_no_resume(self):
        motor = self.server.commands.send("nautilus-01", "propulsion", left_pct=30, right_pct=30, duration_ms=1000)
        pump = self.server.commands.send("nautilus-01", "pump", enabled=True, duration_ms=5000)
        self.until(lambda: self.ack(motor, "applied") and self.ack(pump, "applied"))
        self.wifi.online = False
        before = time.monotonic()
        self.runtime.update()
        self.assertLess(time.monotonic() - before, 0.1)
        self.assertEqual(self.motors.applied_throttle, (0, 0))
        self.assertFalse(self.pump.is_on)
        self.until(lambda: any(event["resource"] == "status" and event["payload"]["online"] is False for event in self.output.events))
        self.wifi.online = True
        self.until(lambda: self.runtime.client.connected)
        self.assertEqual(self.motors.applied_throttle, (0, 0))
        self.assertFalse(self.pump.is_on)
        self.assertEqual(self.motors.applied_count, 1)

    def test_broker_failure_stops_outputs_and_offline_publish_fails(self):
        identifier = self.server.commands.send("nautilus-01", "propulsion", left_pct=30, right_pct=30, duration_ms=1000)
        self.until(lambda: self.ack(identifier, "applied"))
        self.stop_broker()
        self.until(lambda: not self.runtime.client.connected)
        self.assertEqual(self.motors.applied_throttle, (0, 0))
        end = time.monotonic() + 1
        while self.server.transport.connected.is_set() and time.monotonic() < end:
            time.sleep(0.01)
        with self.assertRaises(ConnectionError):
            self.server.commands.send("nautilus-01", "pump", enabled=True, duration_ms=500)

    def test_broker_restart_recreates_server_client_and_resubscribes(self):
        old_client = self.server.transport.client
        self.stop_broker()
        self.until(lambda: not self.runtime.client.connected)
        end = time.monotonic() + 1
        while self.server.transport.connected.is_set() and time.monotonic() < end:
            time.sleep(0.01)
        self.broker = subprocess.Popen([MOSQUITTO, "-c", str(self.conf)], stdout=self.log, stderr=subprocess.STDOUT)
        self.until(lambda: self.runtime.client.connected and self.server.transport.connected.is_set(), timeout=6)
        self.assertIsNot(self.server.transport.client, old_client)
        identifier = self.server.commands.send("nautilus-01", "propulsion", left_pct=30, right_pct=70, duration_ms=100)
        self.until(lambda: self.ack(identifier, "completed"))
        self.assertEqual(self.motors.applied_count, 1)

    def test_stored_retained_command_is_not_executed_after_reconnect(self):
        self.wifi.online = False
        self.runtime.update()
        topic = "nautilus/v1/nautilus-01/command/propulsion"
        payload = dict(schema=1, command_id="retained-old", left_pct=30, right_pct=30, duration_ms=1000)
        published = self.server.transport.client.publish(topic, json.dumps(payload), qos=1, retain=True)
        published.wait_for_publish(timeout=2)
        self.assertTrue(published.is_published())
        self.wifi.online = True
        self.until(lambda: self.runtime.client.connected)
        for _ in range(20):
            self.runtime.update()
            time.sleep(0.005)
        self.assertEqual(self.motors.applied_count, 0)
        self.assertEqual(self.motors.applied_throttle, (0, 0))

    def test_servo_bypass_angle_off_and_disconnect_without_resume(self):
        identifier = self.server.commands.send("nautilus-01", "servo", angle_deg=90)
        self.until(lambda: self.ack(identifier, "applied"))
        self.assertTrue(self.servo.pwm_enabled)
        self.assertEqual(self.servo.target_angle, 90)
        self.until(lambda: any(event["resource"] == "state/actuators"
                              and event["payload"]["servo"].get("pwm_enabled") is True
                              for event in self.output.events))
        off = self.server.commands.send("nautilus-01", "servo", enabled=False)
        self.until(lambda: self.ack(off, "completed"))
        self.assertFalse(self.servo.pwm_enabled)
        identifier = self.server.commands.send("nautilus-01", "servo", angle_deg=45)
        self.until(lambda: self.ack(identifier, "applied"))
        self.wifi.online = False
        self.runtime.update()
        self.assertFalse(self.servo.pwm_enabled)
        self.wifi.online = True
        self.until(lambda: self.runtime.client.connected)
        self.assertFalse(self.servo.pwm_enabled)
        self.assertEqual(self.servo.calls, [90, 45])
        self.assertFalse(self.output.errors)
