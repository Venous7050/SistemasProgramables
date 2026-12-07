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
# Archivo: firmware/tests/unit/test_motor_throttle.py

import unittest
from hal.motor_driver import MotorDriver
from test_motor_driver import Clock, Pin, PWM


class ThrottleTests(unittest.TestCase):
    def setUp(self):
        self.clock, self.pwms = Clock(), []
        def pwm(pin, **kwargs):
            result = PWM(pin, peers=self.pwms, **kwargs)
            self.pwms.append(result)
            return result
        self.motors = MotorDriver(25, 26, 32, 33, pin_factory=Pin,
                                  pwm_factory=pwm, clock=self.clock)
        self.motors.setup()

    def test_independent_pwm_stop_and_legacy_forward(self):
        self.motors.set_throttle(30, 70)
        self.assertAlmostEqual(self.motors.applied_throttle[0], 30, places=2)
        self.assertAlmostEqual(self.motors.applied_throttle[1], 70, places=2)
        self.motors.stop()
        self.assertEqual(self.motors.applied_throttle, (0, 0))
        self.motors.forward(40)
        self.assertAlmostEqual(self.motors.applied_throttle[1], 40, places=2)

    def test_validation_of_both_inputs_is_atomic(self):
        self.motors.set_throttle(20, 20)
        before = [pwm.duty for pwm in self.pwms]
        for value in (True, -1, 101, float("inf"), float("nan")):
            with self.assertRaises(ValueError):
                self.motors.set_throttle(30, value)
            self.assertEqual([pwm.duty for pwm in self.pwms], before)

    def test_zero_side_and_backup_timeout(self):
        self.motors.set_throttle(0, 70)
        self.assertEqual(self.motors.applied_directions, (0, 1))
        self.clock.now = 2000
        self.motors.update()
        self.assertEqual(self.motors.applied_throttle, (0, 0))
