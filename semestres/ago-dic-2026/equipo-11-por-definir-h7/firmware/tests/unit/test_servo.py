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
# Archivo: firmware/tests/unit/test_servo.py

"""Pruebas locales: nunca importan machine ni generan señal eléctrica."""

import runpy
from pathlib import Path
import unittest
from unittest.mock import patch

import config
from app import App
from core import states
from core.components import register_components, register_servo
from hal.servo import Servo


class Pin:
    OUT = 1

    def __init__(self, number, mode, *, value):
        self.number = number
        self.mode = mode
        self.value = value

    def init(self, mode, *, value):
        self.mode = mode
        self.value = value


class PWM16:
    def __init__(self, pin, *, freq, duty_u16):
        self.pin = pin
        self.frequency = freq
        self.duties = [duty_u16]
        self.closed = False
        self.fail_write = False
        self.fail_close = False

    def duty_u16(self, duty):
        self.duties.append(duty)
        if self.fail_write:
            self.fail_write = False
            raise OSError("PWM write")

    def deinit(self):
        if self.fail_close:
            self.fail_close = False
            raise OSError("PWM deinit")
        self.closed = True


class PWM(PWM16):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.pulses = []

    def duty_ns(self, pulse):
        self.pulses.append(pulse)
        if self.fail_write:
            self.fail_write = False
            raise OSError("PWM ns")


class ServoTests(unittest.TestCase):
    def setUp(self):
        self.pwms = []
        self.pins = []

        def pins(number, mode, *, value):
            pin = Pin(number, mode, value=value)
            self.pins.append(pin)
            return pin
        pins.OUT = Pin.OUT
        self.pin_factory = pins
        self.pwm_class = PWM

        def pwms(pin, **kwargs):
            pwm = self.pwm_class(pin, **kwargs)
            self.pwms.append(pwm)
            return pwm
        self.pwm_factory = pwms
        logging = patch("app.log")
        logging.start()
        self.addCleanup(logging.stop)

    def servo(self, **overrides):
        args = dict(pin=99, pin_factory=self.pin_factory, pwm_factory=self.pwm_factory)
        args.update(overrides)
        return Servo(**args)

    def test_initialization_no_position_means_no_pulses(self):
        servo = self.servo()
        self.assertFalse(servo.is_initialized)
        self.assertIsNone(servo.target_angle)
        self.assertEqual(self.pins, [])
        servo.init()
        servo.init()
        for _ in range(3):
            servo.update()
        self.assertEqual(len(self.pwms), 1)
        self.assertEqual(self.pwms[0].frequency, 50)
        self.assertEqual(self.pwms[0].duties, [0])
        self.assertEqual(self.pwms[0].pulses, [])
        self.assertTrue(servo.is_initialized)
        with self.assertRaises(AttributeError):
            servo.target_angle = 45
        with self.assertRaises(AttributeError):
            servo.is_initialized = True

    def test_degrees_pulses_and_redundant_writes(self):
        servo = self.servo()
        servo.init()
        for angle in (0, 90, 180, 180):
            servo.set_angle(angle)
            self.assertEqual(servo.target_angle, angle)
        self.assertEqual(self.pwms[0].pulses, [1000000, 1500000, 2000000])
        self.assertEqual(self.pwms[0].duties, [0])

    def test_independent_pulse_and_logical_ranges(self):
        servo = self.servo(min_angle=30, max_angle=150, min_pulse_us=1100,
                           max_pulse_us=1900, center_angle=80)
        servo.init()
        servo.set_angle(30)
        servo.center()
        servo.set_angle(150)
        self.assertEqual(self.pwms[0].pulses, [1100000, 1433333, 1900000])

    def test_fallback_to_u16_without_duty_ns(self):
        self.pwm_class = PWM16
        servo = self.servo(initial_angle=90)
        servo.init()
        servo.set_angle(0)
        servo.set_angle(180)
        self.assertEqual(self.pwms[0].duties, [0, 4915, 3277, 6554])
        self.assertEqual(self.pwms[0].frequency, 50)

    def test_configured_initial_center_open_close_in_reversed_order(self):
        servo = self.servo(initial_angle=85, center_angle=80,
                           open_angle=60, closed_angle=120)
        servo.init()
        self.assertEqual(servo.target_angle, 85)
        servo.center()
        self.assertEqual(servo.target_angle, 80)
        servo.open()
        self.assertEqual(servo.target_angle, 60)
        servo.close()
        self.assertEqual(servo.target_angle, 120)

    def test_uncalibrated_open_and_close_are_rejected_without_output(self):
        servo = self.servo()
        servo.init()
        for operation in (servo.open, servo.close):
            with self.assertRaises(ValueError):
                operation()
        self.assertEqual(self.pwms[0].pulses, [])

    def test_invalid_angles_leave_target_and_output_unchanged(self):
        servo = self.servo(initial_angle=90)
        servo.init()
        for value in (-1, 181, True, None, "90", float("nan"), float("inf")):
            with self.assertRaises(ValueError):
                servo.set_angle(value)
        self.assertEqual(servo.target_angle, 90)
        self.assertEqual(self.pwms[0].pulses, [1500000])

    def test_invalid_configurations_rejected_before_gpio(self):
        for args in (dict(pin=None), dict(pin=True), dict(pin=-1),
                     dict(frequency_hz=60), dict(frequency_hz=True),
                     dict(min_pulse_us=0), dict(max_pulse_us=20000),
                     dict(min_pulse_us=2000, max_pulse_us=1000),
                     dict(min_pulse_us=1000.5), dict(min_angle=180),
                     dict(max_angle=float("inf")), dict(center_angle=181),
                     dict(open_angle=60), dict(closed_angle=120),
                     dict(open_angle=90, closed_angle=90),
                     dict(open_angle=-1, closed_angle=90), dict(initial_angle=181)):
            with self.assertRaises(ValueError):
                self.servo(**args).init()
        self.assertEqual(self.pins, [])
        self.assertEqual(self.pwms, [])

    def test_deinit_no_new_position_and_idempotent(self):
        servo = self.servo(initial_angle=90)
        servo.init()
        servo.deinit()
        servo.deinit()
        self.assertFalse(servo.is_initialized)
        self.assertEqual(servo.target_angle, 90)
        self.assertEqual(self.pwms[0].pulses, [1500000])
        self.assertEqual(self.pwms[0].duties[-1], 0)
        self.assertTrue(self.pwms[0].closed)
        self.assertEqual(self.pins[0].value, 0)
        with self.assertRaises(RuntimeError):
            servo.set_angle(90)

    def test_partial_pwm_initialization_failure_restores_pin(self):
        def broken(*args, **kwargs):
            raise OSError("PWM constructor")
        servo = self.servo(pwm_factory=broken)
        with self.assertRaises(OSError):
            servo.init()
        self.assertFalse(servo.is_initialized)
        self.assertEqual(self.pins[0].value, 0)
        servo.deinit()

    def test_initial_position_failure_releases_pwm(self):
        def broken(pin, **kwargs):
            pwm = self.pwm_factory(pin, **kwargs)
            pwm.fail_write = True
            return pwm
        servo = self.servo(initial_angle=90, pwm_factory=broken)
        with self.assertRaises(OSError):
            servo.init()
        self.assertTrue(self.pwms[0].closed)
        self.assertFalse(servo.is_initialized)
        self.assertIsNone(servo.target_angle)

    def test_position_failure_is_terminal_and_preserves_last_target(self):
        servo = self.servo(initial_angle=90)
        servo.init()
        self.pwms[0].fail_write = True
        with self.assertRaises(OSError):
            servo.set_angle(120)
        self.assertEqual(servo.target_angle, 90)
        self.assertTrue(self.pwms[0].closed)
        with self.assertRaises(RuntimeError):
            servo.set_angle(60)

    def test_failed_close_still_restores_pin_and_allows_retry(self):
        servo = self.servo(initial_angle=90)
        servo.init()
        self.pwms[0].fail_close = True
        with self.assertRaises(OSError):
            servo.deinit()
        self.assertEqual(self.pins[0].value, 0)
        self.assertFalse(servo.is_initialized)
        servo.deinit()
        self.assertTrue(self.pwms[0].closed)

    def test_zero_duty_failure_still_attempts_deinit(self):
        servo = self.servo()
        servo.init()
        self.pwms[0].fail_write = True
        with self.assertRaises(OSError):
            servo.deinit()
        self.assertTrue(self.pwms[0].closed)
        servo.deinit()

    def test_disabled_creates_nothing_and_app_runs(self):
        with patch.object(config, "SERVO_ENABLED", False), \
                patch.object(config, "PUMP_ENABLED", False), \
                patch.object(config, "MOTORS_ENABLED", False), \
                patch("hal.servo.Servo") as factory:
            app = App(0)
            register_components(app)
            app.run(max_cycles=2)
            factory.assert_not_called()
        self.assertEqual(app.state, states.STOPPED)

    def test_enabled_registration_maps_config_and_app_lifecycle(self):
        servo = self.servo()
        with patch.object(config, "SERVO_ENABLED", True), \
                patch.object(config, "SERVO_PIN", 99), \
                patch("hal.servo.Servo", return_value=servo) as factory:
            app = App(0)
            self.assertIs(register_servo(app), servo)
            self.assertIsNone(factory.call_args.kwargs["initial_angle"])
            app.setup()
            self.assertTrue(servo.is_initialized)
            app.step()
            servo.center()
            app.shutdown()
            self.assertTrue(self.pwms[0].closed)

    def test_app_closes_other_components_after_servo_failure(self):
        events = []

        class Other:
            def setup(self):
                events.append("setup")

            def update(self):
                events.append("update")

            def shutdown(self):
                events.append("shutdown")

        app = App(0)
        app.register(Other())
        servo = self.servo(pin=None)
        app.register(servo)
        with self.assertRaises(ValueError):
            app.setup()
        self.assertEqual(events, ["setup", "shutdown"])
        self.assertEqual(app.state, states.ERROR)

    def test_pin_conflicts_with_enabled_components_are_rejected(self):
        with patch.object(config, "SERVO_ENABLED", True), \
                patch.object(config, "PUMP_ENABLED", True), \
                patch.object(config, "SERVO_PIN", config.PUMP_RELAY_PIN):
            with self.assertRaises(ValueError):
                register_servo(App(0))
        with patch.object(config, "SERVO_ENABLED", True), \
                patch.object(config, "MOTORS_ENABLED", True), \
                patch.object(config, "SERVO_PIN", config.MOTOR_LEFT_FORWARD_PIN):
            with self.assertRaises(ValueError):
                register_servo(App(0))

    def test_manual_script_import_is_inert_and_default_run_refused(self):
        path = Path(__file__).parents[1] / "test_servo.py"
        with patch("core.components.create_servo") as factory:
            script = runpy.run_path(str(path), run_name="manual_servo")
            factory.assert_not_called()
            with patch.object(config, "SERVO_TEST_ENABLED", False):
                with self.assertRaises(ValueError):
                    script["main"]()
            factory.assert_not_called()

    def test_manual_movements_require_confirmation_and_skip_outside_range(self):
        path = Path(__file__).parents[1] / "test_servo.py"
        script = runpy.run_path(str(path), run_name="manual_servo")
        servo = self.servo()
        servo.init()
        with patch("builtins.input", return_value="NO"), patch("builtins.print"):
            script["move"](servo, "centro", 90)
        with patch("builtins.input") as confirm, patch("builtins.print"):
            script["move"](servo, "inválido", 181)
            confirm.assert_not_called()
        self.assertEqual(self.pwms[0].pulses, [])

    def test_manual_script_finally_releases_on_interrupt(self):
        path = Path(__file__).parents[1] / "test_servo.py"
        servo = self.servo()
        with patch("core.components.create_servo", return_value=servo), \
                patch.object(config, "SERVO_TEST_ENABLED", True), \
                patch.object(config, "SERVO_ENABLED", False), \
                patch("builtins.print"), \
                patch("builtins.input", side_effect=["SI", KeyboardInterrupt]):
            script = runpy.run_path(str(path), run_name="manual_servo")
            with self.assertRaises(KeyboardInterrupt):
                script["main"]()
        self.assertFalse(servo.is_initialized)
        self.assertTrue(self.pwms[0].closed)


if __name__ == "__main__":
    unittest.main()
