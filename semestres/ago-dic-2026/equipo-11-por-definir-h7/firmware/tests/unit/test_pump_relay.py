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
# Archivo: firmware/tests/unit/test_pump_relay.py

"""GPIO y reloj locales: nunca se importa machine ni se accede a hardware."""

import runpy
from pathlib import Path
import unittest
from unittest.mock import patch

import config
from app import App
from core import states
from core.components import register_components
from hal.pump_relay import PumpRelay


class FakePin:
    OUT = 1

    def __init__(self, number, mode, *, value):
        self.number = number
        self.mode = mode
        self.values = [value]
        self.fail_next = False

    def value(self, value):
        self.values.append(value)
        if self.fail_next:
            self.fail_next = False
            raise OSError("GPIO")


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


class PumpTests(unittest.TestCase):
    def setUp(self):
        self.clock = Clock()
        self.pins = []

        def factory(number, mode, *, value):
            pin = FakePin(number, mode, value=value)
            self.pins.append(pin)
            return pin

        factory.OUT = FakePin.OUT
        self.factory = factory
        self.pump = self.make_pump()
        logging = patch("app.log")
        logging.start()
        self.addCleanup(logging.stop)

    def make_pump(self, **overrides):
        args = dict(pin=99, active_low=True, max_on_ms=1000,
                    pin_factory=self.factory,
                    clock=self.clock)
        args.update(overrides)
        return PumpRelay(**args)

    def test_initialization_is_lazy_and_off(self):
        self.assertEqual(self.pins, [])
        self.assertFalse(self.pump.is_on)
        self.pump.init()
        self.pump.init()
        self.assertEqual(len(self.pins), 1)
        self.assertEqual(self.pins[0].values, [1])
        self.assertFalse(self.pump.is_on)
        with self.assertRaises(AttributeError):
            self.pump.is_on = True

    def test_both_polarities_and_repeated_operations(self):
        for active_low in (True, False):
            pump = self.make_pump(active_low=active_low)
            pump.init()
            pin = self.pins[-1]
            off = int(active_low)
            pump.off()
            pump.on()
            pump.on()
            self.assertTrue(pump.is_on)
            pump.off()
            pump.off()
            self.assertFalse(pump.is_on)
            self.assertEqual(pin.values, [off, 1 - off, off])

    def test_timeout_and_on_does_not_reset_timer_across_wrap(self):
        self.clock.now = 65000
        self.pump.init()
        self.pump.on()
        self.clock.now += 999
        self.pump.on()
        self.pump.update()
        self.assertTrue(self.pump.is_on)
        self.clock.now += 1
        self.pump.update()
        self.assertFalse(self.pump.is_on)
        self.assertEqual(self.pins[0].values, [1, 0, 1])

    def test_deinit_keeps_output_inactive_and_is_idempotent(self):
        self.pump.init()
        self.pump.on()
        self.pump.deinit()
        self.pump.deinit()
        self.pump.off()
        self.assertFalse(self.pump.is_on)
        self.assertEqual(self.pins[0].mode, FakePin.OUT)
        self.assertEqual(self.pins[0].values, [1, 0, 1])
        with self.assertRaises(RuntimeError):
            self.pump.on()

    def test_validation_before_touching_gpio(self):
        for overrides in (dict(pin=None), dict(pin=-1), dict(pin=True),
                          dict(active_low=0),
                          dict(max_on_ms=0), dict(max_on_ms=32768)):
            with self.assertRaises(ValueError):
                self.make_pump(**overrides).init()
        self.assertEqual(self.pins, [])

    def test_initialization_failure_is_fatal_to_app(self):
        def broken(*args, **kwargs):
            raise OSError("constructor GPIO")
        broken.OUT = 1
        app = App(0)
        pump = self.make_pump(pin_factory=broken)
        app.register(pump)
        with self.assertRaises(OSError):
            app.setup()
        self.assertEqual(app.state, states.ERROR)
        self.assertFalse(pump.is_on)
        pump.deinit()

    def test_update_clock_failure_attempts_off_and_app_closes(self):
        app = App(0)
        app.register(self.pump)
        app.setup()
        self.pump.on()
        self.clock.fail = True
        with self.assertRaises(OSError):
            app.step()
        self.assertEqual(app.state, states.ERROR)
        self.assertFalse(self.pump.is_on)
        self.assertEqual(self.pins[0].values[-1], 1)

    def test_on_write_failure_attempts_off(self):
        self.pump.init()
        self.pins[0].fail_next = True
        with self.assertRaises(OSError):
            self.pump.on()
        self.assertFalse(self.pump.is_on)
        self.assertEqual(self.pins[0].values, [1, 0, 1])

    def test_timeout_write_failure_is_retried_and_propagated(self):
        self.pump.init()
        self.pump.on()
        self.clock.now = 1000
        self.pins[0].fail_next = True
        with self.assertRaises(OSError):
            self.pump.update()
        self.assertFalse(self.pump.is_on)
        self.assertEqual(self.pins[0].values[-2:], [1, 1])

    def test_failed_deinit_can_be_retried(self):
        self.pump.init()
        self.pump.on()
        self.pins[0].fail_next = True
        with self.assertRaises(OSError):
            self.pump.deinit()
        self.assertTrue(self.pump.is_on)
        self.pump.deinit()
        self.assertFalse(self.pump.is_on)

    def test_disabled_does_not_construct_controller(self):
        with patch.object(config, "PUMP_ENABLED", False):
            with patch("hal.pump_relay.PumpRelay") as factory:
                app = App(0)
                self.assertIsNone(register_components(app))
                app.run(max_cycles=2)
                factory.assert_not_called()
        self.assertEqual(app.state, states.STOPPED)
        self.assertEqual(self.pins, [])

    def test_enabled_registration_uses_config_without_turning_on(self):
        def create(**kwargs):
            return PumpRelay(pin_factory=self.factory, clock=self.clock, **kwargs)
        with patch.object(config, "PUMP_ENABLED", True), \
                patch.object(config, "PUMP_RELAY_PIN", 99), \
                patch("hal.pump_relay.PumpRelay", side_effect=create):
            app = App(0)
            pump = register_components(app)
            self.assertEqual(self.pins, [])
            app.setup()
            self.assertFalse(pump.is_on)
            pump.on()
            app.step()
            app.shutdown()
            self.assertFalse(pump.is_on)
            self.assertEqual(self.pins[0].values, [1, 0, 1])

    def test_enabled_with_missing_gpio_fails_closed(self):
        with patch.object(config, "PUMP_ENABLED", True), \
                patch.object(config, "PUMP_RELAY_PIN", None):
            app = App(0)
            register_components(app)
            with self.assertRaises(ValueError):
                app.run(max_cycles=1)
            self.assertEqual(app.state, states.ERROR)
        self.assertEqual(self.pins, [])

    def test_manual_test_import_is_inert_and_default_run_refused(self):
        path = Path(__file__).parents[1] / "test_pump.py"
        with patch("hal.pump_relay.PumpRelay") as factory:
            script = runpy.run_path(str(path), run_name="manual_diagnostic")
            factory.assert_not_called()
            with patch.object(config, "PUMP_TEST_ENABLED", False):
                with self.assertRaises(ValueError):
                    script["main"]()
            factory.assert_not_called()

    def test_manual_test_finally_turns_off_on_exception(self):
        path = Path(__file__).parents[1] / "test_pump.py"
        with patch("hal.pump_relay.PumpRelay", return_value=self.pump), \
                patch.object(config, "PUMP_TEST_ENABLED", True), \
                patch.object(config, "PUMP_RELAY_PIN", 99), \
                patch("core.clock.sleep_ms", side_effect=RuntimeError("prueba")), \
                patch("builtins.print"):
            script = runpy.run_path(str(path), run_name="manual_diagnostic")
            with self.assertRaises(RuntimeError):
                script["main"]()
        self.assertFalse(self.pump.is_on)
        self.assertEqual(self.pins[0].values, [1, 0, 1])


if __name__ == "__main__":
    unittest.main()
