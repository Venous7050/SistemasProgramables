# MEOWGUARD — Sistemas Programables
# Integrantes: Mónica Moreno Torres (23241119) y Leonardo Gael Niño Cabrera (23240382)
# Archivo: test_navigation.py
# Objetivo: Verificar mediante pruebas automatizadas los comportamientos descritos en este módulo.

import sys as _sys, pathlib as _pl
_sys.path[:0] = [str(_pl.Path(__file__).resolve().parents[1]), str(_pl.Path(__file__).resolve().parents[2] / 'firebase')]
import unittest
from navigation import Navigator, FrontFilter, REVERSE_MAX_MS, SETTLE_MS, TURN_MS, MAX_TURN_STEPS, SLOW_SPEED, CRUISE_SPEED, decode_front_pulse, TURN_SPEED, TURN_START_SPEED, TURN_START_MS, CLEAR_FORWARD_MS, RECOVERY_REVERSE_MS, RECOVERY_FORWARD_MS, RECOVERY_FORWARD_SPEED, RECOVERY_STOP_CM

def ticks_diff(a, b):
    return (a - b + (1 << 29)) % (1 << 30) - (1 << 29)

class NavigationTests(unittest.TestCase):

    def setUp(self):
        self.nav = Navigator(ticks_diff)

    def step(self, t=0, cm=100, valid=True):
        return self.nav.step(t, cm, valid)

    def finish_first_escape(self):
        self.step(cm=20)
        self.step(25, 50)
        self.step(25 + SETTLE_MS, 60)
        self.assertEqual(self.step(50 + SETTLE_MS, 60)[0], 'r')
        end = 25 + SETTLE_MS + TURN_MS
        self.step(end, 60)
        end += SETTLE_MS
        self.assertEqual(self.step(end, 60)[0], 'f')
        return end

    def test_free_path_and_caution(self):
        self.assertEqual(self.step(), ('f', CRUISE_SPEED, CRUISE_SPEED))
        self.assertEqual(self.step(25, 40), ('f', SLOW_SPEED, SLOW_SPEED))

    def test_obstacle_stops_before_reverse(self):
        self.assertEqual(self.step(cm=20)[0], 's')
        self.assertEqual(self.nav.state, 'reverse')
        self.assertEqual(self.step(25, 24)[0], 'b')

    def test_normal_collision_threshold_is_20cm(self):
        self.assertEqual(self.step(cm=20.1)[0], 'f')
        self.assertEqual(self.step(25, 20)[0], 's')
        self.assertEqual(self.nav.state, 'reverse')

    def test_reverse_requires_50_then_turn_then_forward(self):
        self.step(cm=20)
        self.assertEqual(self.step(25, 49)[0], 'b')
        self.assertEqual(self.step(50, 50)[0], 's')
        self.assertEqual(self.nav.state, 'before_turn')
        self.assertEqual(self.step(50 + SETTLE_MS, 60)[0], 's')
        self.assertEqual(self.nav.state, 'turn')
        self.assertEqual(self.step(75 + SETTLE_MS, 60)[0], 'r')
        end = 50 + SETTLE_MS + TURN_MS
        self.assertEqual(self.step(end, 60)[0], 's')
        self.assertEqual(self.step(end + SETTLE_MS, 60)[0], 'f')

    def test_reverse_timeout_waits_then_resumes_turn_when_front_clears(self):
        self.step(cm=20)
        self.assertEqual(self.step(REVERSE_MAX_MS, 30)[0], 's')
        self.assertIsNone(self.nav.fault)
        self.assertEqual(self.nav.state, 'reverse_wait')
        self.assertEqual(self.step(REVERSE_MAX_MS + 25, 100)[0], 's')
        self.assertEqual(self.nav.state, 'before_turn')
        self.step(REVERSE_MAX_MS + 25 + SETTLE_MS, 100)
        self.assertEqual(self.step(REVERSE_MAX_MS + 50 + SETTLE_MS, 100)[0], 'r')

    def test_reverse_timeout_never_restarts_reverse_while_front_remains_near(self):
        self.step(cm=20)
        self.step(REVERSE_MAX_MS, 30)
        for delta, distance in ((25, 20), (100, 49), (4000, 25)):
            self.assertEqual(self.step(REVERSE_MAX_MS + delta, distance)[0], 's')
            self.assertEqual(self.nav.state, 'reverse_wait')
            self.assertTrue(self.nav.reverse_used)
            self.assertIsNone(self.nav.fault)

    def test_reverse_wait_survives_invalid_readings_until_clearance_recovers(self):
        self.step(cm=20)
        self.step(REVERSE_MAX_MS, 30)
        self.assertEqual(self.step(REVERSE_MAX_MS + 25, None, False)[0], 's')
        self.assertEqual(self.nav.state, 'reverse_wait')
        self.assertEqual(self.step(REVERSE_MAX_MS + 50, 20)[0], 's')
        self.assertEqual(self.nav.state, 'reverse_wait')
        self.assertEqual(self.step(REVERSE_MAX_MS + 75, 58.2)[0], 's')
        self.assertEqual(self.nav.state, 'before_turn')

    def test_reverse_wait_resumes_for_confirmed_no_echo_policy(self):
        self.step(cm=20)
        self.step(REVERSE_MAX_MS, 30)
        self.assertEqual(self.nav.step(REVERSE_MAX_MS + 25, None, True, True)[0], 's')
        self.assertEqual(self.nav.state, 'before_turn')

    def test_reverse_sensor_failure_cannot_restart_timer(self):
        self.step(cm=20)
        self.assertEqual(self.step(25, None, False)[0], 's')
        self.assertIsNotNone(self.nav.fault)
        self.assertEqual(self.step(50, 20)[0], 's')

    def test_stale_or_invalid_front_stops(self):
        self.assertEqual(self.step(valid=False)[0], 's')
        self.assertEqual(self.step(cm=None)[0], 's')

    def test_no_forward_after_turn_until_50(self):
        self.nav.begin_turn(0)
        self.step(TURN_MS, 49)
        self.assertEqual(self.step(TURN_MS + SETTLE_MS, 49)[0], 's')
        self.assertEqual(self.nav.state, 'turn')

    def test_repeated_turns_keep_direction(self):
        self.nav.begin_turn(0)
        direction = self.nav.direction
        self.step(TURN_MS, 30)
        self.step(TURN_MS + SETTLE_MS, 30)
        self.assertEqual(self.nav.direction, direction)

    def test_first_turn_limit_starts_reverse_and_switches_direction(self):
        t = 0
        self.nav.begin_turn(t)
        for _ in range(MAX_TURN_STEPS):
            t += TURN_MS
            self.step(t, 30)
            t += SETTLE_MS
            self.step(t, 30)
        self.assertIsNone(self.nav.fault)
        self.assertEqual(self.nav.state, 'recover_reverse')
        self.assertEqual(self.nav.direction, 'l')
        self.assertEqual(self.step(t + 25, 30)[0], 'b')

    def test_more_than_eight_turns_allowed_without_changing_direction(self):
        t = 0
        self.nav.begin_reverse(t)
        self.step(25, 50)
        t = 25 + SETTLE_MS
        self.step(t, 60)
        for _ in range(8):
            t += TURN_MS
            self.step(t, 30)
            t += SETTLE_MS
            self.step(t, 30)
        self.assertEqual(self.nav.steps, 9)
        self.assertIsNone(self.nav.fault)
        self.assertEqual(self.step(t + 25, 30)[0], 'r')

    def test_reverse_deadline_survives_clock_wrap(self):
        start = (1 << 30) - 500
        self.step(start, 20)
        self.assertEqual(self.step(0, 30)[0], 'b')
        deadline = (start + REVERSE_MAX_MS) % (1 << 30)
        self.assertEqual(self.step(deadline, 30)[0], 's')

    def test_front_filter_close_immediate_clearance_filtered(self):
        f = FrontFilter()
        for _ in range(3):
            f.update(100)
        self.assertEqual(f.update(10), 10)
        f.update(10)
        self.assertEqual(f.update(100), 10)
        self.assertEqual(f.update(100), 100)

    def test_invalid_reading_clears_history(self):
        f = FrontFilter()
        f.update(100)
        self.assertIsNone(f.update(None))
        self.assertEqual(f.good, 0)
        self.assertIsNone(f.update(401))
        self.assertEqual(f.update(20), 20)
        self.assertEqual(f.good, 1)

    def test_no_echo_advances_slowly_without_fake_distance(self):
        result = self.nav.step(0, None, True, assumed_clear=True)
        self.assertEqual(result, ('f', SLOW_SPEED, SLOW_SPEED))

    def test_no_echo_does_not_override_stale_data(self):
        result = self.nav.step(0, None, False, assumed_clear=True)
        self.assertEqual(result[0], 's')

    def test_no_echo_reverse_finishes_then_turns_before_advancing(self):
        self.step(cm=20)
        self.assertEqual(self.nav.step(25, None, True, True)[0], 's')
        self.assertEqual(self.nav.state, 'before_turn')
        self.nav.step(25 + SETTLE_MS, None, True, True)
        self.assertEqual(self.nav.state, 'turn')
        self.assertEqual(self.nav.step(50 + SETTLE_MS, None, True, True)[0], 'r')
        end = 25 + SETTLE_MS + TURN_MS
        self.nav.step(end, None, True, True)
        self.assertEqual(self.nav.step(end + SETTLE_MS, None, True, True), ('f', SLOW_SPEED, SLOW_SPEED))

    def test_three_no_echo_samples_confirm_assumption(self):
        f = FrontFilter()
        for _ in range(2):
            self.assertIsNone(f.update(None, no_echo=True))
            self.assertFalse(f.assumed_clear)
        self.assertIsNone(f.update(None, no_echo=True))
        self.assertTrue(f.assumed_clear)
        self.assertEqual(f.good, 3)

    def test_single_missing_echo_does_not_erase_close_obstacle(self):
        f = FrontFilter()
        f.update(20)
        self.assertEqual(f.update(None, no_echo=True), 20)
        self.assertFalse(f.assumed_clear)
        self.assertEqual(f.update(None, no_echo=True), 20)
        self.assertIsNone(f.update(None, no_echo=True))
        self.assertTrue(f.assumed_clear)

    def test_close_reading_after_no_echo_acts_immediately(self):
        f = FrontFilter()
        for _ in range(3):
            f.update(None, no_echo=True)
        self.assertEqual(f.update(15), 15)
        self.assertFalse(f.assumed_clear)
        self.assertEqual(self.step(cm=f.last_value)[0], 's')
        self.assertEqual(self.nav.state, 'reverse')

    def test_real_error_resets_no_echo_assumption(self):
        f = FrontFilter()
        for _ in range(3):
            f.update(None, no_echo=True)
        f.update(None)
        self.assertFalse(f.assumed_clear)
        self.assertEqual(f.good, 0)
        f.update(None, no_echo=True)
        self.assertFalse(f.assumed_clear)

    def test_pulse_decoding_separates_timeouts_from_bad_measurements(self):
        for pulse in (-1, -2):
            self.assertEqual(decode_front_pulse(pulse), (None, 'no_echo'))
        self.assertEqual(decode_front_pulse(58 * 450), (None, 'out_of_range'))
        self.assertEqual(decode_front_pulse(58), (None, 'invalid'))
        self.assertEqual(decode_front_pulse(0), (None, 'invalid'))
        self.assertEqual(decode_front_pulse(-3), (None, 'invalid'))
        self.assertEqual(decode_front_pulse(58 * 50), (50.0, 'measured'))

    def test_reverse_has_time_to_reach_50_after_old_1200ms_limit(self):
        self.step(cm=20)
        self.assertEqual(self.step(1200, 35)[0], 'b')
        self.assertIsNone(self.nav.fault)
        self.assertEqual(self.step(2000, 50)[0], 's')
        self.assertEqual(self.nav.state, 'before_turn')
        self.step(2000 + SETTLE_MS, 50)
        self.assertEqual(self.step(2025 + SETTLE_MS, 50)[0], 'r')

    def test_redetection_after_brief_clearance_keeps_chosen_direction(self):
        end = self.finish_first_escape()
        self.step(end + 25, 20)
        self.assertEqual(self.nav.direction, 'r')
        self.assertEqual(self.nav.state, 'before_turn')
        self.step(end + 50, 50)
        self.step(end + 50 + SETTLE_MS, 60)
        self.assertEqual(self.step(end + 75 + SETTLE_MS, 60)[0], 'r')
        self.assertEqual(self.nav.steps, 2)

    def test_redetection_does_not_issue_another_reverse(self):
        end = self.finish_first_escape()
        self.assertTrue(self.nav.reverse_used)
        results = [self.step(end + 25, 20)[0], self.step(end + 50, 20)[0],
                   self.step(end + 25 + SETTLE_MS, 20)[0],
                   self.step(end + 50 + SETTLE_MS, 20)[0]]
        self.assertNotIn('b', results)
        self.assertEqual(results[-1], 'r')

    def test_reverse_is_available_again_after_clear_forward_confirmed(self):
        end = self.finish_first_escape()
        self.step(end + CLEAR_FORWARD_MS, 60)
        self.assertFalse(self.nav.reverse_used)
        self.step(end + CLEAR_FORWARD_MS + 25, 20)
        self.assertEqual(self.nav.state, 'reverse')
        self.assertEqual(self.step(end + CLEAR_FORWARD_MS + 50, 20)[0], 'b')

    def test_new_direction_allowed_only_after_confirmed_clear_forward(self):
        end = self.finish_first_escape()
        self.step(end + CLEAR_FORWARD_MS - 1, 60)
        self.assertTrue(self.nav.escape_turn)
        self.step(end + CLEAR_FORWARD_MS, 60)
        self.assertFalse(self.nav.escape_turn)
        self.assertEqual(self.nav.steps, 0)
        self.step(end + CLEAR_FORWARD_MS + 25, 20)
        self.assertEqual(self.nav.direction, 'l')

    def test_near_reading_restarts_clear_forward_confirmation(self):
        end = self.finish_first_escape()
        self.step(end + 1000, 40)
        self.step(end + 1200, 60)
        self.step(end + CLEAR_FORWARD_MS, 60)
        self.assertTrue(self.nav.escape_turn)
        self.step(end + CLEAR_FORWARD_MS + 25, 20)
        self.assertEqual(self.nav.direction, 'r')

    def test_no_echo_does_not_release_direction_lock(self):
        end = self.finish_first_escape()
        self.nav.step(end + 25, None, True, assumed_clear=True)
        self.nav.step(end + CLEAR_FORWARD_MS + 100, None, True, assumed_clear=True)
        self.assertTrue(self.nav.escape_turn)
        self.step(end + CLEAR_FORWARD_MS + 125, 20)
        self.assertEqual(self.nav.direction, 'r')

    def test_invalid_reading_restarts_clear_forward_confirmation(self):
        end = self.finish_first_escape()
        self.step(end + 1000, None, False)
        self.step(end + 1200, 60)
        self.step(end + CLEAR_FORWARD_MS, 60)
        self.assertTrue(self.nav.escape_turn)

    def test_quick_redetections_reach_recovery_instead_of_resetting_budget(self):
        end = self.finish_first_escape()
        for attempt in range(2, MAX_TURN_STEPS + 2):
            self.step(end + 25, 20)
            self.step(end + 50, 50)
            self.step(end + 50 + SETTLE_MS, 60)
            if attempt > MAX_TURN_STEPS:
                self.assertIsNone(self.nav.fault)
                self.assertEqual(self.nav.recovery_stage, 1)
                self.assertEqual(self.nav.state, 'recover_reverse')
                self.assertEqual(self.nav.direction, 'l')
                break
            self.assertEqual(self.step(end + 75 + SETTLE_MS, 60)[0], 'r')
            end += 50 + SETTLE_MS + TURN_MS
            self.step(end, 60)
            end += SETTLE_MS
            self.step(end, 60)

    def test_clear_forward_confirmation_survives_clock_wrap(self):
        self.nav.escape_turn = True
        start = (1 << 30) - 500
        self.step(start, 60)
        self.step((start + CLEAR_FORWARD_MS) % (1 << 30), 60)
        self.assertFalse(self.nav.escape_turn)

    def test_turn_has_start_power_then_running_power(self):
        self.nav.begin_turn(0)
        self.assertEqual(self.step(25, 60), ('r', TURN_START_SPEED, TURN_START_SPEED))
        self.assertEqual(self.step(TURN_START_MS, 60), ('r', TURN_SPEED, TURN_SPEED))
        self.assertEqual(self.step(TURN_MS, 60)[0], 's')

    def test_invalid_front_before_turn_keeps_pending_turn(self):
        self.step(cm=20)
        self.step(25, 50)
        self.assertEqual(self.step(50, None, False)[0], 's')
        self.assertEqual(self.nav.pending_state, 'before_turn')
        self.step(75, 60)
        self.assertEqual(self.nav.state, 'before_turn')
        self.step(75 + SETTLE_MS, 60)
        self.assertEqual(self.step(100 + SETTLE_MS, 60)[0], 'r')

    def test_invalid_front_midturn_resumes_turn_not_forward(self):
        self.nav.begin_turn(0)
        self.step(25, 60)
        self.step(50, None, False)
        self.step(75, None, False)
        self.assertEqual(self.nav.pending_state, 'turn')
        self.step(100, 60)
        self.assertEqual(self.nav.state, 'turn')
        self.assertEqual(self.step(125, 60)[0], 'r')
if __name__ == '__main__':
    unittest.main()
