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
# Archivo: firmware/tests/unit/test_motor_driver.py

"""Pruebas sin machine ni hardware, con verificación de exclusión por motor."""

import runpy
from pathlib import Path
import unittest
from unittest.mock import patch

import config
from app import App
from core import states
from core.components import register_components, register_motors
from hal.motor_driver import MotorDriver
from hal.pump_relay import PumpRelay


class Clock:
    PERIOD = 65536

    def __init__(self):
        self.now = 0
        self.fail = False

    def ticks_ms(self):
        if self.fail:
            raise OSError("reloj")
        return self.now % self.PERIOD

    def ticks_add(self, value, delta):
        return (value + delta) % self.PERIOD

    def ticks_diff(self, a, b):
        half = self.PERIOD // 2
        return (a - b + half) % self.PERIOD - half


class Pin:
    OUT = 1

    def __init__(self, number, mode, *, value):
        self.number = number
        self.mode = mode
        self.level = value

    def init(self, mode, *, value):
        self.mode = mode
        self.level = value

    def value(self, value):
        self.level = value


class PWM:
    def __init__(self, pin, *, freq, duty_u16, peers):
        self.pin = pin
        self.freq = freq
        self.duty = duty_u16
        self.peers = peers
        self.writes = []
        self.fail_write = False
        self.fail_deinit = False
        self.closed = False

    def duty_u16(self, value):
        self.duty = value
        self.writes.append(value)
        for start in (0, 2):
            if len(self.peers) > start + 1:
                assert not (self.peers[start].duty and self.peers[start + 1].duty), \
                    "Ambos sentidos activos simultáneamente"
        if self.fail_write:
            self.fail_write = False
            raise OSError("PWM write")

    def deinit(self):
        if self.fail_deinit:
            self.fail_deinit = False
            raise OSError("PWM deinit")
        self.closed = True
        self.duty = 0


class MotorTests(unittest.TestCase):
    def setUp(self):
        self.clock = Clock()
        self.pwms = []
        self.pins = []
        self.fail_constructor = None

        def pins(number, mode, *, value):
            pin = Pin(number, mode, value=value)
            self.pins.append(pin)
            return pin
        pins.OUT = Pin.OUT
        self.pin_factory = pins

        def pwms(pin, *, freq, duty_u16):
            if len(self.pwms) == self.fail_constructor:
                raise OSError("PWM init")
            pwm = PWM(pin, freq=freq, duty_u16=duty_u16, peers=self.pwms)
            self.pwms.append(pwm)
            return pwm
        self.pwm_factory = pwms
        self.motors = self.make_motors()
        logging = patch("app.log")
        logging.start()
        self.addCleanup(logging.stop)

    def make_motors(self, **overrides):
        args = dict(left_forward_pin=1, left_reverse_pin=2,
                    right_forward_pin=3, right_reverse_pin=4,
                    pin_factory=self.pin_factory, pwm_factory=self.pwm_factory,
                    clock=self.clock)
        args.update(overrides)
        return MotorDriver(**args)

    def duties(self):
        return [pwm.duty for pwm in self.pwms]

    def test_lazy_init_stopped_and_idempotent(self):
        self.assertEqual(self.pins, [])
        self.motors.init()
        self.motors.init()
        self.assertEqual(len(self.pwms), 4)
        self.assertEqual(self.duties(), [0] * 4)
        self.assertEqual(self.motors.requested_directions, (0, 0))
        self.assertTrue(all(pin.level == 0 for pin in self.pins))
        self.motors.stop()

    def test_all_movements_and_equal_opposite_rotation_duty(self):
        self.motors.init()
        cases = (("forward", (1, 1)), ("reverse", (-1, -1)),
                 ("turn_left", (0, 1)), ("turn_right", (1, 0)),
                 ("rotate_left", (-1, 1)), ("rotate_right", (1, -1)),
                 ("left_forward", (1, 0)), ("left_reverse", (-1, 0)),
                 ("right_forward", (0, 1)), ("right_reverse", (0, -1)))
        for name, directions in cases:
            self.motors.stop()
            self.clock.now += 100
            getattr(self.motors, name)(40)
            self.assertEqual(self.motors.requested_directions, directions)
            self.assertEqual(self.motors.applied_directions, directions)
            expected = []
            for direction in directions:
                expected.extend([26214 if direction == 1 else 0,
                                 26214 if direction == -1 else 0])
            self.assertEqual(self.duties(), expected)

    def test_speed_preserves_directions_and_pwm_resources(self):
        self.motors.init()
        self.motors.rotate_left()
        originals = list(self.pwms)
        for speed in (25, 50, 75, 100):
            self.motors.set_speed(speed)
            self.assertEqual(self.motors.applied_directions, (-1, 1))
            duty = int(speed * 65535 / 100 + 0.5)
            self.assertEqual(self.duties(), [0, duty, duty, 0])
        self.assertEqual(self.pwms, originals)
        self.motors.stop()
        self.motors.set_speed(50)
        self.assertEqual(self.duties(), [0] * 4)
        self.motors.rotate_right()
        self.clock.now += 100
        self.motors.update()
        self.assertEqual(self.duties(), [32768, 0, 0, 32768])

    def test_zero_speed_stops_and_requires_new_movement(self):
        self.motors.init()
        self.motors.forward()
        self.motors.set_speed(0)
        self.assertEqual(self.duties(), [0] * 4)
        self.motors.set_speed(60)
        self.motors.update()
        self.assertEqual(self.duties(), [0] * 4)
        self.motors.forward()
        self.assertEqual(self.motors.speed, 60)
        self.assertEqual(self.duties(), [39321, 0, 39321, 0])

    def test_invalid_speeds_do_not_renew_commands(self):
        self.motors.init()
        self.motors.forward()
        for value in (-1, 101, True, "50", None, float("nan"), float("inf")):
            with self.assertRaises(ValueError):
                self.motors.set_speed(value)
        with self.assertRaises(ValueError):
            self.motors.reverse(101)
        self.clock.now = 2000
        self.motors.update()
        self.assertEqual(self.duties(), [0] * 4)

    def test_speed_limit_and_configuration_validation_before_gpio(self):
        for args in (dict(left_forward_pin=None), dict(left_forward_pin=2),
                     dict(default_speed=51, max_speed=50), dict(max_speed=101),
                     dict(frequency_hz=0), dict(reverse_deadtime_ms=-1),
                     dict(command_timeout_ms=0), dict(command_timeout_ms=32768),
                     dict(left_inverted=1)):
            with self.assertRaises(ValueError):
                self.make_motors(**args).init()
        self.assertEqual(self.pins, [])
        limited = self.make_motors(max_speed=50)
        limited.init()
        with self.assertRaises(ValueError):
            limited.forward(51)

    def test_inverted_mounting(self):
        motors = self.make_motors(left_inverted=True, right_inverted=True)
        motors.init()
        motors.forward(50)
        self.assertEqual(motors.requested_directions, (1, 1))
        self.assertEqual(motors.applied_directions, (-1, -1))
        self.assertEqual(self.duties(), [0, 32768, 0, 32768])

    def test_mixed_transition_keeps_unchanged_motor_pwm(self):
        self.motors.init()
        self.motors.forward()
        right_writes = list(self.pwms[2].writes)
        self.motors.rotate_left()
        self.assertEqual(self.motors.requested_directions, (-1, 1))
        self.assertEqual(self.motors.applied_directions, (0, 1))
        self.clock.now = 99
        self.motors.update()
        self.assertEqual(self.motors.applied_directions, (0, 1))
        self.clock.now = 100
        self.motors.update()
        self.assertEqual(self.motors.applied_directions, (-1, 1))
        self.assertEqual(self.pwms[2].writes, right_writes)
        self.motors.reverse()
        self.assertEqual(self.motors.applied_directions, (-1, 0))
        self.clock.now = 200
        self.motors.update()
        self.assertEqual(self.motors.applied_directions, (-1, -1))
        self.motors.rotate_right()
        self.assertEqual(self.motors.applied_directions, (0, -1))
        self.clock.now = 300
        self.motors.update()
        self.assertEqual(self.motors.applied_directions, (1, -1))

    def test_stop_cancels_pending_and_cannot_bypass_deadtime(self):
        self.motors.init()
        self.motors.forward()
        self.motors.reverse()
        self.motors.stop()
        self.clock.now = 100
        self.motors.update()
        self.assertEqual(self.duties(), [0] * 4)
        self.motors.forward()
        self.motors.stop()
        self.motors.reverse()
        self.assertEqual(self.duties(), [0] * 4)
        self.clock.now = 199
        self.motors.update()
        self.assertEqual(self.duties(), [0] * 4)
        self.clock.now = 200
        self.motors.update()
        self.assertEqual(self.motors.applied_directions, (-1, -1))

    def test_pending_command_can_be_replaced_without_stale_activation(self):
        self.motors.init()
        self.motors.forward()
        self.motors.reverse()
        self.motors.rotate_right()
        self.assertEqual(self.motors.applied_directions, (1, 0))
        self.clock.now = 100
        self.motors.update()
        self.assertEqual(self.motors.applied_directions, (1, -1))

    def test_timeout_wraparound_and_speed_is_not_renewal(self):
        self.clock.now = 65000
        self.motors.init()
        self.motors.forward()
        self.clock.now += 1999
        self.motors.set_speed(50)
        self.assertEqual(self.motors.applied_directions, (1, 1))
        self.clock.now += 1
        self.motors.update()
        self.assertEqual(self.motors.requested_directions, (0, 0))
        self.assertEqual(self.duties(), [0] * 4)

    def test_renewal_is_only_valid_movement_and_preserves_pending_deadtime(self):
        self.motors.init()
        self.motors.forward()
        self.clock.now = 1900
        self.motors.forward()
        self.clock.now = 2100
        self.motors.update()
        self.assertEqual(self.motors.applied_directions, (1, 1))
        self.motors.reverse()
        self.clock.now += 50
        self.motors.reverse(50)
        self.clock.now += 50
        self.motors.update()
        self.assertEqual(self.motors.applied_directions, (-1, -1))

    def test_timeout_cancels_pending_and_late_command_still_waits(self):
        motors = self.make_motors(reverse_deadtime_ms=3000)
        motors.init()
        motors.forward()
        motors.reverse()
        self.clock.now = 2000
        motors.update()
        self.clock.now = 3000
        motors.update()
        self.assertEqual(self.duties(), [0] * 4)
        motors.forward()
        self.clock.now = 5000
        motors.reverse()  # Sin update previo, también se detecta vencimiento.
        self.assertEqual(self.duties(), [0] * 4)

    def test_deadtime_crosses_wrap(self):
        self.clock.now = 65500
        self.motors.init()
        self.motors.forward()
        self.motors.reverse()
        self.clock.now += 100
        self.motors.update()
        self.assertEqual(self.motors.applied_directions, (-1, -1))

    def test_partial_init_failure_releases_created_resources(self):
        self.fail_constructor = 2
        with self.assertRaises(OSError):
            self.motors.init()
        self.assertTrue(all(pwm.closed for pwm in self.pwms))
        self.assertTrue(all(pin.level == 0 for pin in self.pins))
        self.motors.deinit()

    def test_write_failure_stops_both_and_is_terminal(self):
        self.motors.init()
        self.pwms[0].fail_write = True
        with self.assertRaises(OSError):
            self.motors.forward()
        self.assertEqual(self.duties(), [0] * 4)
        with self.assertRaises(RuntimeError):
            self.motors.forward()
        self.motors.deinit()
        self.assertTrue(all(pwm.closed for pwm in self.pwms))

    def test_stop_write_failure_attempts_other_motor_and_deinit(self):
        self.motors.init()
        self.motors.forward()
        self.pwms[0].fail_write = True
        with self.assertRaises(OSError):
            self.motors.stop()
        self.assertEqual(self.duties(), [0] * 4)
        self.motors.deinit()
        self.assertTrue(all(pwm.closed for pwm in self.pwms))

    def test_release_failure_does_not_skip_other_resources_and_allows_retry(self):
        self.motors.init()
        self.motors.forward()
        self.pwms[0].fail_deinit = True
        with self.assertRaises(OSError):
            self.motors.deinit()
        self.assertTrue(all(pwm.closed for pwm in self.pwms[1:]))
        self.motors.deinit()
        self.motors.deinit()
        self.assertTrue(all(pwm.closed for pwm in self.pwms))
        self.assertTrue(all(pin.level == 0 for pin in self.pins))

    def test_app_update_failure_stops_motors_and_pump(self):
        app = App(0)
        pump = PumpRelay(27, True, 5000, pin_factory=Pin, clock=self.clock)
        app.register(pump)
        app.register(self.motors)
        app.setup()
        pump.on()
        self.motors.forward()
        self.clock.fail = True
        with self.assertRaises(OSError):
            app.step()
        self.assertEqual(app.state, states.ERROR)
        self.assertFalse(pump.is_on)
        self.assertTrue(all(pwm.closed for pwm in self.pwms))

    def test_registration_disabled_and_enabled_with_pump(self):
        app = App(0)
        with patch.object(config, "MOTORS_ENABLED", False), \
                patch.object(config, "PUMP_ENABLED", False), \
                patch("hal.motor_driver.MotorDriver") as factory:
            self.assertIsNone(register_components(app))
            app.run(max_cycles=1)
            factory.assert_not_called()
        with patch.object(config, "MOTORS_ENABLED", True), \
                patch.object(config, "PUMP_ENABLED", True), \
                patch("core.components.create_motor_driver", return_value=self.motors), \
                patch("hal.pump_relay.PumpRelay", return_value=PumpRelay(
                    27, True, 5000, pin_factory=Pin, clock=self.clock)):
            app = App(0)
            pump = register_components(app)
            app.setup()
            self.assertFalse(pump.is_on)
            self.assertEqual(self.duties(), [0] * 4)
            self.motors.forward()
            pump.on()
            app.step()
            app.shutdown()
            self.assertFalse(pump.is_on)
            self.assertTrue(all(pwm.closed for pwm in self.pwms))

    def test_registration_uses_configuration_and_rejects_shared_pump_pin(self):
        with patch.object(config, "MOTORS_ENABLED", True), \
                patch("hal.motor_driver.MotorDriver", return_value=self.motors) as factory:
            app = App(0)
            self.assertIs(register_motors(app), self.motors)
            self.assertEqual(factory.call_args.kwargs["command_timeout_ms"], 2000)
        with patch.object(config, "MOTORS_ENABLED", True), \
                patch.object(config, "PUMP_ENABLED", True), \
                patch.object(config, "MOTOR_LEFT_FORWARD_PIN", config.PUMP_RELAY_PIN):
            with self.assertRaises(ValueError):
                register_components(App(0))

    def test_manual_test_import_and_default_execution_never_create_motor(self):
        path = Path(__file__).parents[1] / "test_motors.py"
        with patch("core.components.create_motor_driver") as factory:
            script = runpy.run_path(str(path), run_name="manual_diagnostic")
            factory.assert_not_called()
            with patch.object(config, "MOTORS_TEST_ENABLED", False):
                with self.assertRaises(ValueError):
                    script["main"]()
            factory.assert_not_called()

    def test_manual_confirmation_and_exception_close_outputs(self):
        path = Path(__file__).parents[1] / "test_motors.py"
        script = runpy.run_path(str(path), run_name="manual_diagnostic")
        self.motors.init()
        with patch("builtins.input", return_value="NO"), patch("builtins.print"):
            script["exercise"](self.motors, "caso", self.motors.forward)
        self.assertEqual(self.duties(), [0] * 4)
        def broken_sleep(milliseconds):
            raise RuntimeError("prueba")

        with patch("builtins.input", return_value="SI"), \
                patch.dict(script["exercise"].__globals__, sleep_ms=broken_sleep):
            with self.assertRaises(RuntimeError):
                script["exercise"](self.motors, "caso", self.motors.rotate_left)
        self.assertEqual(self.duties(), [0] * 4)


if __name__ == "__main__":
    unittest.main()
