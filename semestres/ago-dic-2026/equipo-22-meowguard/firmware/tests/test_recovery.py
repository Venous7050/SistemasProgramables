# MEOWGUARD — Sistemas Programables
# Integrantes: Mónica Moreno Torres (23241119) y Leonardo Gael Niño Cabrera (23240382)
# Archivo: test_recovery.py
# Objetivo: Verificar mediante pruebas automatizadas los comportamientos descritos en este módulo.

import sys as _sys, pathlib as _pl
_sys.path[:0] = [str(_pl.Path(__file__).resolve().parents[1]), str(_pl.Path(__file__).resolve().parents[2] / 'firebase')]
import unittest
from navigation import (Navigator, MAX_TURN_STEPS, TURN_MS, SETTLE_MS,
                        RECOVERY_REVERSE_MS, RECOVERY_FORWARD_MS,
                        RECOVERY_FORWARD_SPEED, CLEAR_FORWARD_MS)


def ticks_diff(a, b):
    return ((a - b + (1 << 29)) % (1 << 30)) - (1 << 29)


class RecoveryTests(unittest.TestCase):
    def setUp(self):
        self.nav = Navigator(ticks_diff)

    def step(self, now, cm=30, valid=True, assumed_clear=False):
        return self.nav.step(now, cm, valid, assumed_clear)

    def reach_limit(self, stage=0, now=0):
        self.nav.escape_turn = True
        self.nav.direction = 'r' if stage == 0 else 'l'
        self.nav.recovery_stage = stage
        self.nav.steps = MAX_TURN_STEPS
        return self.nav.begin_turn(now)

    def exhaust_round(self, now):
        self.assertEqual(self.nav.state, 'turn')
        for _ in range(MAX_TURN_STEPS):
            now += TURN_MS
            self.step(now)
            now += SETTLE_MS
            self.step(now)
        return now

    def test_complete_three_round_recovery_eventually_stops(self):
        now = 0
        self.nav.begin_turn(now)
        now = self.exhaust_round(now)
        self.assertEqual((self.nav.state, self.nav.direction), ('recover_reverse', 'l'))
        self.assertEqual(self.step(now + 25)[0], 'b')
        now += RECOVERY_REVERSE_MS
        self.assertEqual(self.step(now)[0], 's')
        now += SETTLE_MS
        self.step(now)
        self.assertEqual(self.step(now + 25)[0], 'l')
        now = self.exhaust_round(now)
        self.assertEqual(self.nav.state, 'before_recovery_forward')
        now += SETTLE_MS
        self.assertEqual(self.step(now)[0], 'f')
        now += RECOVERY_FORWARD_MS
        self.assertEqual(self.step(now)[0], 's')
        now += SETTLE_MS
        self.step(now)
        now = self.exhaust_round(now)
        self.assertIsNotNone(self.nav.fault)
        self.assertEqual(self.nav.state, 'blocked')
        self.assertEqual(self.step(now + 25, 100)[0], 's')

    def test_reverse_recovery_stops_as_soon_as_front_reaches_50cm(self):
        self.assertEqual(self.reach_limit()[0], 's')
        self.assertEqual(self.step(25, 30)[0], 'b')
        self.assertEqual(self.step(50, 50)[0], 's')
        self.assertEqual(self.nav.state, 'before_turn')
        self.step(50 + SETTLE_MS, 100)
        self.assertEqual(self.step(50 + SETTLE_MS + 25, 100)[0], 'l')

    def test_recovery_reverse_never_starts_when_front_already_clear(self):
        self.reach_limit()
        self.assertEqual(self.step(25, 80)[0], 's')
        self.assertEqual(self.nav.state, 'before_turn')

    def test_recovery_reverse_stops_on_confirmed_no_echo(self):
        self.reach_limit()
        self.assertEqual(self.step(25, None, True, True)[0], 's')
        self.assertEqual(self.nav.state, 'before_turn')

    def test_forward_recovery_waits_then_advances_inside_normal_25cm_limit(self):
        self.reach_limit(1)
        self.assertEqual(self.nav.active_stop_cm(), 10)
        self.assertEqual(self.step(SETTLE_MS - 1, 20)[0], 's')
        self.assertEqual(self.step(SETTLE_MS, 20), ('f', RECOVERY_FORWARD_SPEED, RECOVERY_FORWARD_SPEED))
        self.assertEqual(self.nav.active_stop_cm(), 10)

    def test_forward_stops_at_10cm_then_retries_same_direction(self):
        self.reach_limit(1)
        self.step(SETTLE_MS, 20)
        self.assertEqual(self.step(SETTLE_MS + 25, 10)[0], 's')
        self.assertEqual(self.nav.active_stop_cm(), 20)
        self.assertEqual(self.nav.state, 'before_turn')
        self.step(2 * SETTLE_MS + 25, 10)
        self.assertEqual(self.step(2 * SETTLE_MS + 50, 10)[0], 'l')

    def test_forward_never_starts_when_already_at_10cm_or_less(self):
        for distance in (10, 9, 2):
            self.nav.reset()
            self.reach_limit(1)
            self.assertEqual(self.step(SETTLE_MS, distance)[0], 's')
            self.assertEqual(self.nav.state, 'before_turn')

    def test_forward_time_limit_does_not_wait_indefinitely_for_10cm(self):
        self.reach_limit(1)
        self.step(SETTLE_MS, 30)
        self.assertEqual(self.step(SETTLE_MS + RECOVERY_FORWARD_MS - 1, 30)[0], 'f')
        self.assertEqual(self.step(SETTLE_MS + RECOVERY_FORWARD_MS, 30)[0], 's')
        self.assertEqual(self.nav.state, 'before_turn')

    def test_no_echo_skips_forward_approach_and_retries_turn(self):
        self.reach_limit(1)
        self.assertEqual(self.step(SETTLE_MS, None, True, True)[0], 's')
        self.assertEqual(self.nav.state, 'before_turn')

    def test_losing_echo_during_forward_stops_approach(self):
        self.reach_limit(1)
        self.step(SETTLE_MS, 20)
        self.assertEqual(self.step(SETTLE_MS + 25, None, True, True)[0], 's')
        self.assertEqual(self.nav.state, 'before_turn')

    def test_invalid_front_during_forward_latches_stop(self):
        self.reach_limit(1)
        self.step(SETTLE_MS, 20)
        self.assertEqual(self.step(SETTLE_MS + 25, None, False)[0], 's')
        self.assertIn('avance de recuperacion', self.nav.fault)
        self.assertEqual(self.step(SETTLE_MS + 50, 100)[0], 's')

    def test_invalid_front_during_reverse_latches_stop(self):
        self.reach_limit()
        self.assertEqual(self.step(25, None, False)[0], 's')
        self.assertIsNotNone(self.nav.fault)

    def test_clear_forward_resets_recovery_budget(self):
        self.nav.escape_turn = True
        self.nav.recovery_stage = 2
        self.nav.steps = 5
        self.step(0, 60)
        self.step(CLEAR_FORWARD_MS, 60)
        self.assertEqual(self.nav.recovery_stage, 0)
        self.assertEqual(self.nav.steps, 0)
        self.assertFalse(self.nav.escape_turn)

    def test_normal_front_limit_stays_at_20cm(self):
        self.assertEqual(self.nav.active_stop_cm(), 20)
        self.assertEqual(self.step(0, 20)[0], 's')
        self.assertEqual(self.nav.state, 'reverse')

    def test_reverse_timer_survives_clock_wrap(self):
        start = (1 << 30) - 100
        self.reach_limit(now=start)
        self.assertEqual(self.step(0)[0], 'b')
        self.assertEqual(self.step((start + RECOVERY_REVERSE_MS) % (1 << 30))[0], 's')

    def test_forward_timer_survives_clock_wrap(self):
        start = (1 << 30) - 100
        self.reach_limit(1, now=start - SETTLE_MS)
        self.step(start, 20)
        end = (start + RECOVERY_FORWARD_MS) % (1 << 30)
        self.assertEqual(self.step(end, 20)[0], 's')


if __name__ == '__main__':
    unittest.main()
