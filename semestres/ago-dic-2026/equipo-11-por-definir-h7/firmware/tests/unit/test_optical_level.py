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
# Archivo: firmware/tests/unit/test_optical_level.py

import unittest
from unittest.mock import patch
import config
from core.components import create_optical_level
from core.optical_level import distance_from_voltage
from core.mqtt.serializer import telemetry
from hal.optical_level import OpticalLevelSensor


class Clock:
    now = 0
    def ticks_ms(self): return self.now
    def ticks_diff(self, a, b): return (a - b + 512) % 1024 - 512
    def ticks_add(self, a, b): return (a + b) % 1024


class ADC:
    def __init__(self, values): self.values = list(values)
    def read_uv(self):
        value = self.values.pop(0)
        if isinstance(value, Exception): raise value
        return value


class OpticalTest(unittest.TestCase):
    def test_conversion_and_range(self):
        self.assertAlmostEqual(distance_from_voltage(1), 270 / 24.6)
        self.assertAlmostEqual(distance_from_voltage(0.4), 30)
        self.assertAlmostEqual(distance_from_voltage(2.65), 4)
        for value in (0, -1, float('nan'), float('inf'), 0.1, 3.2):
            self.assertIsNone(distance_from_voltage(value))

    def test_cooperative_samples_and_interval(self):
        clock = Clock()
        adc = ADC([1000000, 1200000, 1000000])
        sensor = OpticalLevelSensor(34, samples=2, sample_gap_ms=5, warmup_ms=100,
                                    interval_ms=50, clock=clock, adc=adc,
                                    empty_distance_cm=25, full_distance_cm=5)
        sensor.setup()
        clock.now = 99
        sensor.update()
        self.assertEqual(len(adc.values), 3)
        clock.now = 100
        sensor.update()
        sensor.update()
        self.assertEqual(len(adc.values), 2)
        clock.now = 105
        self.assertAlmostEqual(sensor.update(), 270 / (26 * 1.1 - 1.4))
        self.assertEqual(sensor.measurement_count, 1)
        self.assertEqual(sensor.last_status, sensor.OK)
        self.assertAlmostEqual(sensor.last_voltage_v, 1.1)
        self.assertIsNotNone(sensor.snapshot()['fill_percent'])
        payload = telemetry(sensor, 'optical/tank', 0)
        self.assertEqual(payload['distance_cm'], sensor.last_distance_cm)
        self.assertEqual(payload['fill_percent'], sensor.snapshot()['fill_percent'])
        clock.now = 154
        sensor.update()
        self.assertEqual(len(adc.values), 1)
        clock.now = 155
        sensor.update()
        self.assertEqual(len(adc.values), 0)
        sensor.shutdown()
        self.assertIsNone(sensor.snapshot()['fill_percent'])

    def test_invalid_and_recovery(self):
        clock = Clock()
        adc = ADC([1000000, OSError('ADC'), 0, 1200000])
        sensor = OpticalLevelSensor(34, samples=1, warmup_ms=0, interval_ms=1,
                                    adc=adc, clock=clock)
        sensor.setup()
        sensor.update()
        old = sensor.last_distance_cm
        clock.now += 1
        sensor.update()
        self.assertEqual(sensor.last_status, sensor.READ_ERROR)
        self.assertEqual(sensor.last_distance_cm, old)
        self.assertIsNone(sensor.snapshot()['fill_percent'])
        self.assertIsNone(telemetry(sensor, 'optical/tank', 0)['distance_cm'])
        clock.now += 1
        sensor.update()
        self.assertEqual(sensor.last_status, sensor.OUT_OF_RANGE)
        clock.now += 1
        sensor.update()
        self.assertEqual(sensor.last_status, sensor.OK)
        sensor.shutdown()
        sensor.shutdown()

    def test_pin_and_composition_conflicts(self):
        clock = Clock()
        with self.assertRaises(ValueError):
            OpticalLevelSensor(4, adc=ADC([]), clock=clock).setup()
        with patch.object(config, 'OPTICAL_LEVEL_ADC_PIN', config.GPS_RX_PIN):
            with self.assertRaises(ValueError): create_optical_level()
        with patch.object(config, 'ULTRASONIC_TANK_ENABLED', True):
            with self.assertRaises(ValueError): create_optical_level()

    def test_owned_adc_setup_and_cleanup(self):
        class OwnedADC(ADC):
            ATTN_11DB = 3
            def __init__(self, pin):
                super().__init__([1000000])
                self.pin = pin
                self.attenuation = None
                self.closed = False
            def atten(self, value): self.attenuation = value
            def deinit(self): self.closed = True
        sensor = OpticalLevelSensor(34, samples=1, warmup_ms=0, clock=Clock(),
                                    adc_factory=OwnedADC, pin_factory=lambda pin: pin)
        sensor.setup()
        adc = sensor._adc
        self.assertEqual((adc.pin, adc.attenuation), (34, 3))
        sensor.update()
        sensor.shutdown()
        self.assertTrue(adc.closed)

    def test_divider_scale(self):
        sensor = OpticalLevelSensor(34, samples=1, warmup_ms=0, voltage_scale=2,
                                    adc=ADC([500000]), clock=Clock())
        sensor.setup()
        sensor.update()
        self.assertEqual(sensor.last_voltage_v, 1.0)
        self.assertAlmostEqual(sensor.last_distance_cm, distance_from_voltage(1.0))

    def test_calibration_and_adc_validation(self):
        with self.assertRaises(ValueError):
            OpticalLevelSensor(34, adc=ADC([]), clock=Clock(),
                               empty_distance_cm=10, full_distance_cm=20).setup()
        sensor = OpticalLevelSensor(34, adc=ADC([float('nan')]), clock=Clock(),
                                    samples=1, warmup_ms=0)
        sensor.setup()
        sensor.update()
        self.assertEqual(sensor.last_status, sensor.READ_ERROR)
