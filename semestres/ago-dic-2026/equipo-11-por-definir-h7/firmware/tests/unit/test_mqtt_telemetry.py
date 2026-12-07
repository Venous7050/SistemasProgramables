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
# Archivo: firmware/tests/unit/test_mqtt_telemetry.py

import unittest
from types import SimpleNamespace
from core.mqtt.serializer import telemetry
from core.mqtt.telemetry_publisher import TelemetryPublisher
from test_motor_driver import Clock


class TelemetryTests(unittest.TestCase):
    def sensor(self):
        return SimpleNamespace(is_initialized=True, measurement_count=1,
                               last_status="OK", last_measurement_ms=100,
                               last_distance_cm=35.7, last_sample={
                                   "accel": dict(x=0, y=0, z=1), "gyro": dict(x=1, y=2, z=3)})

    def test_imu_conversion_once_and_no_gyro_rescaling(self):
        sensor = self.sensor()
        data = telemetry(sensor, "imu", 4)
        self.assertEqual(data["accel_m_s2"]["z"], 9.80665)
        self.assertEqual(data["gyro_deg_s"], dict(x=1, y=2, z=3))
        self.assertEqual(sensor.last_sample["accel"]["z"], 1)
        self.assertEqual(telemetry(sensor, "imu", 5)["accel_m_s2"]["z"], 9.80665)

    def test_failed_attempt_uses_null_and_current_attempt_timestamp(self):
        for source in ("imu", "ultrasonic/front"):
            sensor = self.sensor()
            sensor.last_status = "TIMEOUT"
            sensor.last_measurement_ms = 200
            data = telemetry(sensor, source, 1)
            self.assertFalse(data["valid"])
            self.assertEqual(data["ticks_ms"], 200)
            self.assertEqual(data["error"], "timeout")
            self.assertIsNone(data["accel_m_s2"] if source == "imu" else data["distance_cm"])

    def test_freshness_publication_interval_seq_and_wrap(self):
        clock, sensor, output = Clock(), self.sensor(), []
        clock.now = 65500
        publisher = TelemetryPublisher(lambda *args, **kwargs: output.append((args, kwargs)),
                                        {"ultrasonic/tank": (sensor, 1000)}, clock)
        publisher.update()
        clock.now += 1000
        publisher.update()  # No nuevo intento: update() de HAL podría devolver None.
        self.assertEqual(len(output), 1)
        sensor.measurement_count += 1
        sensor.last_status = "READ_ERROR"
        publisher.update()
        self.assertEqual(len(output), 2)
        self.assertEqual(output[-1][0][1]["seq"], 1)
        self.assertIsNone(output[-1][0][1]["distance_cm"])
        self.assertEqual(output[-1][1], dict(qos=0, retain=False))

    def test_front_is_not_throttled_by_tank_publish_period(self):
        clock, front, tank, output = Clock(), self.sensor(), self.sensor(), []
        publisher = TelemetryPublisher(lambda *args, **kwargs: output.append(args),
            {"ultrasonic/front": (front, 200), "ultrasonic/tank": (tank, 1000)}, clock)
        for now in range(0, 1001, 100):
            clock.now = now
            front.measurement_count += 1
            tank.measurement_count += 1
            publisher.update()
        self.assertEqual(sum(row[0] == "telemetry/ultrasonic/front" for row in output), 6)
        self.assertEqual(sum(row[0] == "telemetry/ultrasonic/tank" for row in output), 2)

    def test_disabled_and_never_attempted_sources_publish_nothing(self):
        sensor, output = self.sensor(), []
        publisher = TelemetryPublisher(lambda *args, **kwargs: output.append(args),
            {"imu": (sensor, 200)}, Clock())
        sensor.measurement_count = 0
        publisher.update()
        sensor.measurement_count = 1
        sensor.is_initialized = False
        publisher.update()
        self.assertEqual(output, [])
