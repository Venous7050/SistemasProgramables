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
# Archivo: firmware/tests/unit/test_app.py

"""Pruebas lógicas para CPython; ningún objeto representa lecturas físicas."""

import unittest
from unittest.mock import patch

from app import App
from core import states
import main


class Component:
    def __init__(self, name, events, fail=None):
        self.name = name
        self.events = events
        self.fail = fail

    def _event(self, action):
        self.events.append((self.name, action))
        if action == self.fail:
            raise RuntimeError(self.name + " falló en " + action)

    def setup(self):
        self._event("setup")

    def update(self):
        self._event("update")

    def shutdown(self):
        self._event("shutdown")


class AppTests(unittest.TestCase):
    def setUp(self):
        self.logging = patch("app.log")
        self.logging.start()
        self.addCleanup(self.logging.stop)
        self.events = []
        self.app = App(loop_interval_ms=0)

    def component(self, name, fail=None):
        component = Component(name, self.events, fail)
        self.app.register(component)
        return component

    def test_manual_lifecycle(self):
        self.assertEqual(self.app.state, states.INIT)
        self.component("a")
        self.app.setup()
        self.assertEqual(self.app.state, states.READY)
        self.app.step()
        self.app.shutdown()
        self.app.shutdown()
        self.assertEqual(self.app.state, states.STOPPED)
        self.assertEqual(self.events, [("a", "setup"), ("a", "update"),
                                       ("a", "shutdown")])

    def test_limited_run_order_states_and_pause(self):
        self.component("a")
        self.component("b")
        observed = []
        original = self.app.step

        def step():
            observed.append(self.app.state)
            original()

        with patch.object(self.app, "step", side_effect=step):
            with patch("app.sleep_ms") as pause:
                self.app.run(max_cycles=3)
        self.assertEqual(observed, [states.RUNNING] * 3)
        self.assertEqual(pause.call_count, 2)
        self.assertEqual(self.events, [("a", "setup"), ("b", "setup")]
                         + [("a", "update"), ("b", "update")] * 3
                         + [("b", "shutdown"), ("a", "shutdown")])
        self.assertEqual(self.app.state, states.STOPPED)

    def test_empty_app_and_zero_cycles(self):
        self.app.run(max_cycles=2)
        self.assertEqual(self.app.state, states.STOPPED)
        other = App(0)
        component = Component("a", self.events)
        other.register(component)
        other.run(max_cycles=0)
        self.assertEqual(self.events, [("a", "setup"), ("a", "shutdown")])

    def test_setup_failure_closes_partial_component_in_reverse(self):
        self.component("a")
        self.component("b", "setup")
        self.component("c")
        with self.assertRaises(RuntimeError):
            self.app.setup()
        self.assertEqual(self.events, [("a", "setup"), ("b", "setup"),
                                       ("b", "shutdown"), ("a", "shutdown")])
        self.assertEqual(self.app.state, states.ERROR)
        self.assert_terminal()

    def test_update_failure_stops_later_updates_and_closes(self):
        self.component("a", "update")
        self.component("b")
        with self.assertRaises(RuntimeError):
            self.app.run(max_cycles=5)
        self.assertNotIn(("b", "update"), self.events)
        self.assertEqual(self.events[-2:], [("b", "shutdown"), ("a", "shutdown")])
        self.assertEqual(self.app.state, states.ERROR)
        self.assert_terminal()

    def test_shutdown_failure_does_not_skip_other_components(self):
        self.component("a")
        self.component("b", "shutdown")
        self.app.run(max_cycles=0)
        self.assertEqual(self.events[-2:], [("b", "shutdown"), ("a", "shutdown")])
        self.assertEqual(self.app.state, states.ERROR)
        before = list(self.events)
        self.app.shutdown()
        self.assertEqual(self.events, before)

    def test_pause_failure_closes_resources(self):
        self.component("a")
        with patch("app.sleep_ms", side_effect=RuntimeError("clock")):
            with self.assertRaises(RuntimeError):
                self.app.run(max_cycles=2)
        self.assertEqual(self.app.state, states.ERROR)
        self.assertEqual(self.events[-1], ("a", "shutdown"))

    def test_keyboard_interrupt_during_pause_closes_normally(self):
        self.component("a")
        with patch("app.sleep_ms", side_effect=KeyboardInterrupt):
            self.app.run()
        self.assertEqual(self.app.state, states.STOPPED)
        self.assertEqual(self.events[-1], ("a", "shutdown"))

    def test_invalid_transitions_and_arguments(self):
        with self.assertRaises(RuntimeError):
            self.app.step()
        component = self.component("a")
        with self.assertRaises(ValueError):
            self.app.register(component)
        for invalid in (-1, 1.5, "3"):
            with self.assertRaises(ValueError):
                App(invalid)
            with self.assertRaises(ValueError):
                self.app.run(invalid)
        self.app.setup()
        with self.assertRaises(RuntimeError):
            self.app.register(Component("b", self.events))
        with self.assertRaises(RuntimeError):
            self.app.setup()
        self.app.shutdown()
        self.assert_terminal()

    def assert_terminal(self):
        for operation in (self.app.setup, self.app.step, self.app.run):
            with self.assertRaises(RuntimeError):
                operation()

    def test_main_handles_fatal_error_and_always_closes(self):
        with patch("main.App") as factory, patch("main.log") as logger:
            factory.return_value.run.side_effect = RuntimeError("fatal")
            main.main()
            factory.return_value.shutdown.assert_called_once_with()
            logger.assert_called_once_with("ERROR", "Error fatal: fatal")


if __name__ == "__main__":
    unittest.main()
