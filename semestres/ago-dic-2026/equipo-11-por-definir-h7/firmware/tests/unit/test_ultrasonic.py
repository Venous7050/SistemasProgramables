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
# Archivo: firmware/tests/unit/test_ultrasonic.py

"""Pin, time_pulse_us y reloj simulados. Ninguna acción física."""

import runpy
from pathlib import Path
import unittest
from unittest.mock import patch

import config
from app import App
from core import states
from core.components import create_ultrasonics, register_ultrasonics, register_components
from core.tank_level import calculate_fill_percent
from hal.ultrasonic import UltrasonicSensor, UltrasonicCoordinator
from lib.hcsr04 import HCSR04, EchoTimeout


class Clock:
    PERIOD = 65536

    def __init__(self):
        self.now = 0
        self.sleeps = []

    def ticks_ms(self):
        return self.now % self.PERIOD

    def ticks_add(self, value, delta):
        return (value + delta) % self.PERIOD

    def ticks_diff(self, a, b):
        half = self.PERIOD // 2
        return (a - b + half) % self.PERIOD - half

    def sleep_us(self, duration):
        self.sleeps.append(duration)


class Pin:
    OUT = 1
    IN = 0

    def __init__(self, number, mode, value=None):
        self.number = number
        self.mode = mode
        self.values = [] if value is None else [value]

    def value(self, value):
        self.values.append(value)


class ReadingDriver:
    def __init__(self, readings):
        self.readings = list(readings)
        self.closed = False

    def distance_cm(self):
        value = self.readings.pop(0)
        if isinstance(value, Exception):
            raise value
        return value

    def deinit(self):
        self.closed = True


class UltrasonicTests(unittest.TestCase):
    def setUp(self):
        self.clock = Clock()
        self.pins = []
        self.calls = []
        self.echoes = {}
        self.block_ms = 0

        def pins(number, mode, value=None):
            pin = Pin(number, mode, value)
            self.pins.append(pin)
            return pin
        pins.OUT, pins.IN = Pin.OUT, Pin.IN
        self.pin_factory = pins
        logging = patch("app.log")
        logging.start()
        self.addCleanup(logging.stop)

    def pulse(self, echo, level, timeout):
        self.calls.append((echo.number, self.clock.now, timeout))
        self.assertEqual(level, 1)
        self.clock.now += self.block_ms
        value = self.echoes.get(echo.number, [582])[0]
        values = self.echoes.get(echo.number)
        if values is not None and len(values) > 1:
            values.pop(0)
        if isinstance(value, Exception):
            raise value
        return value

    def library(self, trigger=19, echo=34, **overrides):
        args = dict(pin_factory=self.pin_factory, pulse_us=self.pulse,
                    sleep_us=self.clock.sleep_us)
        args.update(overrides)
        return HCSR04(trigger, echo, **args)

    def sensor(self, trigger=19, echo=34, **overrides):
        args = dict(clock=self.clock, driver_factory=self.library)
        args.update(overrides)
        return UltrasonicSensor(trigger, echo, **args)

    def test_original_library_trigger_formula_timeout_and_pin_reuse(self):
        self.echoes[34] = [582, 5820]
        driver = self.library(echo_timeout_us=12345)
        self.assertEqual(self.pins[0].values, [0])
        self.assertAlmostEqual(driver.distance_cm(), 10)
        self.assertAlmostEqual(driver.distance_cm(), 100)
        self.assertEqual(self.clock.sleeps, [5, 10, 5, 10])
        self.assertEqual(self.pins[0].values, [0, 0, 1, 0, 0, 1, 0])
        self.assertEqual(len(self.pins), 2)
        self.assertEqual(self.calls[0][2], 12345)
        driver.deinit()
        self.assertEqual(self.pins[0].values[-1], 0)

    def test_negative_and_exception_timeouts_never_return_negative_distance(self):
        driver = self.library()
        for value in (-1, -2, OSError(110)):
            self.echoes[34] = [value]
            with self.assertRaises(EchoTimeout):
                driver.distance_cm()
        for value in (0, -3):
            self.echoes[34] = [value]
            with self.assertRaises(ValueError):
                driver.distance_cm()
        self.echoes[34] = [OSError(5)]
        with self.assertRaises(OSError) as error:
            driver.distance_cm()
        self.assertNotIsInstance(error.exception, EchoTimeout)

    def test_trigger_returns_low_if_ten_microsecond_sleep_fails(self):
        def broken_sleep(duration):
            if duration == 10:
                raise OSError("sleep")
        driver = self.library(sleep_us=broken_sleep)
        with self.assertRaises(OSError):
            driver.distance_cm()
        self.assertEqual(self.pins[0].values[-1], 0)

    def test_partial_library_initialization_leaves_trigger_low(self):
        def factory(number, mode, value=None):
            if mode == Pin.IN:
                raise OSError("Echo init")
            return self.pin_factory(number, mode, value)
        factory.OUT, factory.IN = Pin.OUT, Pin.IN
        with self.assertRaises(OSError):
            self.library(pin_factory=factory)
        self.assertEqual(self.pins[0].values[-1], 0)

    def test_library_timeout_validation_before_pins(self):
        for value in (-1, 0, True, 30001, 0.5):
            with self.assertRaises(ValueError):
                self.library(echo_timeout_us=value)
        self.assertEqual(self.pins, [])

    def test_initialization_and_interval_keep_last_valid_reading_and_age(self):
        sensor = self.sensor()
        self.assertFalse(sensor.is_initialized)
        sensor.init()
        sensor.init()
        self.assertEqual(sensor.last_status, sensor.NEVER_READ)
        self.assertIsNone(sensor.age_ms())
        self.assertAlmostEqual(sensor.read_distance_cm(), 10)
        self.assertEqual(sensor.last_valid_ms, 0)
        self.clock.now = 99
        self.assertIsNone(sensor.update())
        self.assertEqual(sensor.measurement_count, 1)
        self.assertEqual(sensor.age_ms(), 99)
        self.clock.now = 100
        sensor.update()
        self.assertEqual(sensor.measurement_count, 2)
        self.assertEqual(len(self.pins), 2)

    def test_statuses_and_failures_preserve_last_valid_not_zero(self):
        readings = ReadingDriver([20, EchoTimeout("echo"), 200, OSError(5),
                                  float("nan"), -1, 0, OSError(110), None])
        sensor = self.sensor(min_distance_cm=2, max_distance_cm=100,
                             driver_factory=lambda *a, **kw: readings)
        sensor.init()
        expected = (sensor.OK, sensor.TIMEOUT, sensor.OUT_OF_RANGE,
                    sensor.READ_ERROR, sensor.READ_ERROR, sensor.READ_ERROR,
                    sensor.READ_ERROR, sensor.TIMEOUT, sensor.READ_ERROR)
        for index, status in enumerate(expected):
            self.clock.now = index * 100
            result = sensor.read_distance_cm()
            self.assertEqual(sensor.last_status, status)
            if index:
                self.assertIsNone(result)
            self.assertEqual(sensor.last_distance_cm, 20)
            self.assertEqual(sensor.last_valid_ms, 0)
            self.assertEqual(sensor.last_measurement_ms, index * 100)
        self.assertEqual(sensor.age_ms(), 800)

    def test_inclusive_range_limits(self):
        readings = ReadingDriver([2, 100, 1.9, 100.1])
        sensor = self.sensor(min_distance_cm=2, max_distance_cm=100,
                             driver_factory=lambda *a, **kw: readings)
        sensor.init()
        for index, expected in enumerate((2, 100, None, None)):
            self.clock.now = index * 100
            self.assertEqual(sensor.read_distance_cm(), expected)

    def test_configuration_and_board_pin_validation_before_hardware(self):
        for args in (dict(trigger=34), dict(echo=6), dict(trigger=0), dict(echo=19),
                     dict(trigger=None), dict(echo=True), dict(interval_ms=0),
                     dict(interval_ms=32768), dict(echo_timeout_us=30001),
                     dict(min_distance_cm=-1), dict(max_distance_cm=float("nan")),
                     dict(min_distance_cm=10, max_distance_cm=5)):
            with self.assertRaises(ValueError):
                self.sensor(**args).init()
        self.assertEqual(self.pins, [])

    def test_interval_and_age_cross_wraparound(self):
        self.clock.now = 65500
        sensor = self.sensor()
        sensor.init()
        sensor.update()
        self.clock.now += 99
        sensor.update()
        self.assertEqual(sensor.measurement_count, 1)
        self.assertEqual(sensor.age_ms(), 99)
        self.clock.now += 1
        sensor.update()
        self.assertEqual(sensor.measurement_count, 2)

    def test_alternation_uses_end_of_reading_and_cannot_be_bypassed(self):
        front, tank = self.sensor(), self.sensor(21, 35)
        group = UltrasonicCoordinator(front, tank, clock=self.clock)
        group.init()
        self.block_ms = 30
        group.update()  # Front inicia en 0, termina en 30.
        tank.update()  # No dispara de inmediato pese a llamada directa.
        self.assertEqual(len(self.calls), 1)
        self.clock.now = 89
        group.update()
        self.assertEqual(len(self.calls), 1)
        self.clock.now = 90
        group.update()  # Tank termina en 120.
        self.clock.now = 179
        front.read_distance_cm()
        self.assertEqual(len(self.calls), 2)
        self.clock.now = 180
        group.update()
        self.assertEqual([(call[0], call[1]) for call in self.calls],
                         [(34, 0), (35, 90), (34, 180)])
        group.deinit()
        self.assertTrue(all(pin.values[-1] == 0 for pin in self.pins if pin.mode == Pin.OUT))

    def test_timeout_does_not_starve_other_sensor(self):
        front, tank = self.sensor(), self.sensor(21, 35)
        self.echoes[34] = [-1]
        group = UltrasonicCoordinator(front, tank, clock=self.clock)
        group.init()
        group.update()
        self.assertEqual(front.last_status, front.TIMEOUT)
        self.clock.now = 60
        group.update()
        self.assertEqual(tank.last_status, tank.OK)
        self.assertEqual([call[0] for call in self.calls], [34, 35])

    def test_single_sensor_respects_both_interval_and_gap_across_wrap(self):
        self.clock.now = 65500
        front = self.sensor(interval_ms=20)
        group = UltrasonicCoordinator(front, min_trigger_interval_ms=60, clock=self.clock)
        group.init()
        group.update()
        self.clock.now += 59
        group.update()
        self.assertEqual(len(self.calls), 1)
        self.clock.now += 1
        group.update()
        self.assertEqual(len(self.calls), 2)

    def test_group_rejects_shared_pins_and_bad_gap(self):
        for gap in (0, -1, 32768):
            with self.assertRaises(ValueError):
                UltrasonicCoordinator(self.sensor(), clock=self.clock,
                                      min_trigger_interval_ms=gap).init()
        with self.assertRaises(ValueError):
            UltrasonicCoordinator(self.sensor(), self.sensor(21, 34), clock=self.clock).init()
        self.assertEqual(self.pins, [])

    def test_coordinator_partial_setup_closes_already_started_sensor(self):
        front = self.sensor()
        tank = self.sensor(21, 35, driver_factory=lambda *a, **kw: self.fail())
        group = UltrasonicCoordinator(front, tank, clock=self.clock)
        with self.assertRaises(AssertionError):
            group.init()
        self.assertFalse(front.is_initialized)
        self.assertEqual(self.pins[0].values[-1], 0)
        group.deinit()

    def test_close_is_idempotent_and_history_is_retained(self):
        sensor = self.sensor()
        sensor.init()
        sensor.update()
        sensor.deinit()
        sensor.deinit()
        self.assertFalse(sensor.is_initialized)
        self.assertAlmostEqual(sensor.last_distance_cm, 10)
        with self.assertRaises(RuntimeError):
            sensor.update()
        self.assertEqual(self.pins[0].values[-1], 0)

    def test_close_failure_still_closes_other_sensor_and_can_be_retried(self):
        front, tank = self.sensor(), self.sensor(21, 35)
        group = UltrasonicCoordinator(front, tank, clock=self.clock)
        group.init()
        with patch.object(tank._driver, "deinit", side_effect=OSError("close")):
            with self.assertRaises(OSError):
                group.deinit()
        self.assertFalse(front.is_initialized)
        self.assertEqual(self.pins[0].values[-1], 0)
        group.deinit()
        group.deinit()
        self.assertEqual(self.pins[2].values[-1], 0)

    def test_fill_calibration_percentage_clamping_and_invalid_reading(self):
        for distance, expected in ((20, 0), (12, 50), (4, 100), (30, 0), (2, 100)):
            self.assertEqual(calculate_fill_percent(distance, 20, 4), expected)
        for reading in (None, 0, -1, float("nan"), float("inf")):
            self.assertIsNone(calculate_fill_percent(reading, 20, 4))
        self.assertIsNone(calculate_fill_percent(10, None, None))
        for empty, full in ((None, 4), (20, None), (4, 20), (20, 20),
                            (0, 0), (20, -1), (float("inf"), 4)):
            with self.assertRaises(ValueError):
                calculate_fill_percent(10, empty, full)

    def test_snapshot_does_not_convert_old_valid_reading_after_failure(self):
        tank = self.sensor()
        self.echoes[34] = [582, -1]
        group = UltrasonicCoordinator(tank_sensor=tank, clock=self.clock,
                                      empty_distance_cm=20, full_distance_cm=4)
        group.init()
        group.update()
        snapshot = group.snapshot()
        self.assertAlmostEqual(snapshot["fill_percent"], 62.5)
        self.assertIsNone(snapshot["front"])
        self.clock.now = 100
        group.update()
        snapshot = group.snapshot()
        self.assertIsNone(snapshot["fill_percent"])
        self.assertAlmostEqual(snapshot["tank"]["distance_cm"], 10)
        self.assertEqual(snapshot["tank"]["status"], tank.TIMEOUT)
        self.assertEqual(snapshot["tank"]["age_ms"], 100)

    def test_disabled_registers_nothing_and_app_runs(self):
        with patch.object(config, "ULTRASONIC_FRONT_ENABLED", False), \
                patch.object(config, "ULTRASONIC_TANK_ENABLED", False), \
                patch("hal.ultrasonic.UltrasonicSensor") as factory:
            app = App(0)
            self.assertIsNone(register_ultrasonics(app))
            register_components(app)
            app.run(max_cycles=2)
            factory.assert_not_called()
        self.assertEqual(app.state, states.STOPPED)

    def test_selected_sensor_registration_and_app_read_failures_are_nonfatal(self):
        front = self.sensor()
        self.echoes[34] = [-2]
        with patch.object(config, "ULTRASONIC_FRONT_ENABLED", True), \
                patch.object(config, "ULTRASONIC_TANK_ENABLED", False), \
                patch.object(config, "ULTRASONIC_FRONT_TRIGGER_PIN", 19), \
                patch.object(config, "ULTRASONIC_FRONT_ECHO_PIN", 34), \
                patch("hal.ultrasonic.UltrasonicSensor", return_value=front) as factory:
            app = App(0)
            group = register_ultrasonics(app)
            group._clock = self.clock
            self.assertIsNone(group.tank_sensor)
            factory.assert_called_once()
            app.setup()
            app.step()
            self.assertEqual(app.state, states.READY)
            self.assertEqual(front.last_status, front.TIMEOUT)
            app.shutdown()
            self.assertFalse(front.is_initialized)

    def test_reserved_actuator_gpio_rejected_even_if_disabled(self):
        with patch.object(config, "ULTRASONIC_FRONT_TRIGGER_PIN", config.SERVO_PIN):
            with self.assertRaises(ValueError):
                create_ultrasonics(True, False)

    def test_manual_script_inert_and_default_execution_refused(self):
        path = Path(__file__).parents[1] / "test_ultrasonic.py"
        with patch("core.components.create_ultrasonics") as factory:
            script = runpy.run_path(str(path), run_name="manual_ultrasonic")
            factory.assert_not_called()
            with patch.object(config, "ULTRASONIC_TEST_ENABLED", False):
                with self.assertRaises(ValueError):
                    script["main"]()
            factory.assert_not_called()

    def test_manual_single_sensor_selection_and_finally_on_interrupt(self):
        group = UltrasonicCoordinator(self.sensor(), clock=self.clock)
        path = Path(__file__).parents[1] / "test_ultrasonic.py"
        with patch.object(config, "ULTRASONIC_TEST_ENABLED", True), \
                patch("builtins.input", return_value="A"), patch("builtins.print"), \
                patch("core.components.create_ultrasonics", return_value=group) as factory, \
                patch("core.clock.sleep_ms", side_effect=KeyboardInterrupt):
            script = runpy.run_path(str(path), run_name="manual_ultrasonic")
            script["main"]()
            factory.assert_called_once_with(front_enabled=True, tank_enabled=False)
        self.assertFalse(group.front_sensor.is_initialized)
        self.assertEqual(self.pins[0].values[-1], 0)


if __name__ == "__main__":
    unittest.main()
