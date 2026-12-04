# MEOWGUARD — Sistemas Programables
# Integrantes: Mónica Moreno Torres (23241119) y Leonardo Gael Niño Cabrera (23240382)
# Archivo: test_main.py
# Objetivo: Verificar mediante pruebas automatizadas los comportamientos descritos en este módulo.

import sys as _sys, pathlib as _pl
_sys.path[:0] = [str(_pl.Path(__file__).resolve().parents[1]), str(_pl.Path(__file__).resolve().parents[2] / 'firebase')]
import asyncio
import importlib.util
import pathlib
import sys
import time
import types
import unittest
from unittest.mock import patch


class EndIteration(BaseException):
    pass


class MainTests(unittest.TestCase):
    source_file = pathlib.Path(__file__).resolve().parents[1] / 'main.py'

    def setUp(self):
        self.now = 1000
        self.pin_numbers = []
        owner = self

        class Pin:
            OUT, IN = 1, 0
            def __init__(self, number, *args, **kwargs):
                owner.pin_numbers.append(number)
                self.number = number
            def off(self):
                pass
            def on(self):
                pass

        class PWM:
            def duty_u16(self, value):
                self.value = value

        async def end_iteration(_):
            raise EndIteration()

        clock = types.SimpleNamespace(**{key: getattr(time, key) for key in dir(time)})
        clock.ticks_ms = lambda: self.now
        clock.ticks_diff = lambda a, b: a - b
        clock.sleep_ms = lambda _: None
        clock.sleep_us = lambda _: None
        scheduler = types.SimpleNamespace(**{key: getattr(asyncio, key) for key in dir(asyncio)})
        scheduler.sleep_ms = end_iteration
        machine = types.SimpleNamespace(Pin=Pin, PWM=PWM, ADC=object, time_pulse_us=lambda *args: 5800)
        spec = importlib.util.spec_from_file_location('firmware_test', self.source_file)
        self.main = importlib.util.module_from_spec(spec)
        with patch.dict(sys.modules, {'machine': machine, 'network': types.SimpleNamespace(),
                                     'time': clock, 'uasyncio': scheduler}):
            spec.loader.exec_module(self.main)
        self.main.motor_pwm = [PWM() for _ in range(4)]
        self.main.front_ok = True
        self.main.front_control_cm = 100
        self.main.last_front = self.now

    def iterate(self):
        with self.assertRaises(EndIteration):
            asyncio.run(self.main.movement_loop())

    def prepare_firebase(self, info, pending=None):
        cfg = {key: getattr(self.main.firebase_config, key) for key in dir(self.main.firebase_config) if key.isupper()}
        cfg['WIFI_SSID'] = 'test-network'
        cfg['WIFI_PASSWORD'] = 'test-password'
        self.main.firebase_config = types.SimpleNamespace(**cfg)
        station = types.SimpleNamespace(active=lambda value: None, isconnected=lambda: True,
                                        ifconfig=lambda: ('192.168.1.50', '', '', ''))
        self.main.network.STA_IF = 0
        self.main.network.WLAN = lambda interface: station
        self.main.firebase_bridge = types.SimpleNamespace(start=lambda: None,
            update=lambda ready, snapshot: None, poll=lambda: (info, pending))

    def iterate_firebase(self):
        with self.assertRaises(EndIteration):
            asyncio.run(self.main.firebase_loop())

    def test_firebase_fresh_command_enters_same_manual_controller(self):
        self.prepare_firebase({'state': 'connected', 'error': None}, (('f', 60), self.now))
        self.iterate_firebase()
        self.iterate()
        self.assertEqual(self.main.control.source, 'firebase')
        self.assertEqual(self.main.last_output, ('f', 60, 60))

    def test_firebase_old_queued_movement_is_not_executed(self):
        self.prepare_firebase({'state': 'connected', 'error': None}, (('f', 60), self.now - 700))
        self.iterate_firebase()
        self.assertEqual(self.main.control.command, 's')

    def test_firebase_outage_stops_cloud_owned_auto(self):
        self.main.apply_command('auto', source='firebase')
        self.iterate()
        self.assertEqual(self.main.last_motion, 'f')
        self.prepare_firebase({'state': 'error', 'error': 'timeout'})
        self.iterate_firebase()
        self.assertEqual(self.main.control.mode, 'manual')
        self.assertEqual(self.main.last_motion, 's')

    def test_firebase_outage_does_not_interrupt_web_auto(self):
        self.main.apply_command('auto', source='web')
        self.iterate()
        self.prepare_firebase({'state': 'error', 'error': 'HTTP 401'})
        self.iterate_firebase()
        self.assertEqual(self.main.control.mode, 'auto')
        self.assertEqual(self.main.last_motion, 'f')

    def test_missing_wifi_does_not_block_existing_motor_controller(self):
        asyncio.run(self.main.firebase_loop())
        self.assertEqual(self.main.firebase_info['state'], 'needs_wifi')
        self.main.apply_command('f', 55, 'web')
        self.iterate()
        self.assertEqual(self.main.last_motion, 'f')

    def test_manual_mqtt_forward_ignores_front_obstacle(self):
        self.main.front_control_cm = 20
        self.main.apply_command('f', 55, 'mqtt')
        self.iterate()
        self.assertEqual(self.main.last_motion, 'f')

    def test_mqtt_motion_timeout_cuts_pwm(self):
        self.main.apply_command('f', 55, 'mqtt')
        self.iterate()
        self.assertEqual(self.main.last_motion, 'f')
        self.now += 651
        self.iterate()
        self.assertEqual(self.main.last_motion, 's')
        self.assertEqual([channel.value for channel in self.main.motor_pwm], [0, 0, 0, 0])

    def test_disconnect_stops_mqtt_owned_auto(self):
        self.main.apply_command('auto', 55, 'mqtt')
        self.iterate()
        self.assertEqual(self.main.last_motion, 'f')
        self.main.mqtt_connection(0, True)
        self.assertEqual(self.main.last_motion, 's')
        self.assertEqual(self.main.control.mode, 'manual')

    def test_unrelated_mqtt_disconnect_does_not_stop_web_auto(self):
        self.main.apply_command('auto', 55, 'web')
        self.iterate()
        self.main.mqtt_connection(0, True)
        self.assertEqual(self.main.control.mode, 'auto')
        self.assertEqual(self.main.last_motion, 'f')

    def test_power_zero_stops_immediately(self):
        self.main.apply_command('f', 55, 'mqtt')
        self.iterate()
        self.main.apply_command(None, 0, 'web')
        self.assertEqual(self.main.last_motion, 's')

    def test_only_ultrasound_and_motor_pins_initialized(self):
        self.assertEqual(set(self.pin_numbers), {13, 33, 27, 32, 25, 26})

    def test_clear_front_requests_forward_on_correct_bridge_inputs(self):
        self.main.apply_command('f', 55, 'web')
        self.iterate()
        state = self.main.status_data()
        self.assertEqual(state['motion'], 'f')
        self.assertEqual(state['gpio_pwm_requested'], {'13': 55, '33': 0, '27': 55, '32': 0})
        expected = 55 * 65535 // 100
        self.assertEqual([channel.value for channel in self.main.motor_pwm], [expected, 0, expected, 0])

    def test_manual_web_forward_ignores_front_obstacle(self):
        self.main.front_control_cm = 20
        self.main.apply_command('f', 55, 'web')
        self.iterate()
        state = self.main.status_data()
        self.assertEqual(state['requested_command'], 'f')
        self.assertEqual(state['motion'], 'f')
        self.assertIn('solo informativo', state['reason'])
        self.assertEqual(state['gpio_pwm_requested'], {'13': 55, '33': 0, '27': 55, '32': 0})

    def test_manual_forward_does_not_require_valid_front_reading(self):
        self.main.front_ok = False
        self.main.apply_command('f', 55, 'web')
        self.iterate()
        self.assertEqual(self.main.last_motion, 'f')

    def test_manual_no_echo_does_not_reduce_selected_power(self):
        self.main.front_filter.assumed_clear = True
        self.main.front_control_cm = None
        self.main.apply_command('f', 70, 'web')
        self.iterate()
        self.assertEqual(self.main.last_output, ('f', 70, 70))

    def test_auto_still_stops_before_reverse_for_front_obstacle(self):
        self.main.front_control_cm = 20
        self.main.apply_command('auto', 55, 'web')
        self.iterate()
        self.assertEqual(self.main.last_motion, 's')
        self.assertEqual(self.main.nav.state, 'reverse')

    def test_auto_still_stops_for_invalid_front_reading(self):
        self.main.front_ok = False
        self.main.apply_command('auto', 55, 'mqtt')
        self.iterate()
        self.assertEqual(self.main.last_motion, 's')

    def test_auto_turn_has_more_pwm_than_cruise_at_same_power_setting(self):
        self.main.apply_command('auto', 55, 'web')
        self.main.nav.begin_turn(self.now)
        self.now += 25
        self.main.last_front = self.now
        self.iterate()
        self.assertEqual(self.main.last_output, ('r', 69, 69))
        self.assertGreater(self.main.last_output[1], self.main.control.power)
        self.assertEqual(self.main.status_data()['gpio_pwm_requested'],
                         {'13': 69, '33': 0, '27': 0, '32': 69})

    def test_auto_recovery_can_approach_20cm_but_stops_at_10cm(self):
        self.main.apply_command('auto', 55, 'web')
        self.main.nav.recovery_stage = 1
        self.main.nav.begin_recovery(self.now)
        self.main.front_control_cm = 20
        self.now += 180
        self.main.last_front = self.now
        self.iterate()
        self.assertEqual(self.main.last_motion, 'f')
        self.assertEqual(self.main.status_data()['front_limit_cm'], 10)
        self.now += 25
        self.main.last_front = self.now
        self.main.front_control_cm = 10
        self.iterate()
        self.assertEqual(self.main.last_motion, 's')
        self.assertEqual(self.main.status_data()['front_limit_cm'], 20)

    def test_manual_stop_interrupts_auto_recovery_immediately(self):
        self.main.apply_command('auto', 55, 'web')
        self.main.nav.begin_recovery(self.now)
        self.main.front_control_cm = 30
        self.now += 25
        self.main.last_front = self.now
        self.iterate()
        self.assertEqual(self.main.last_motion, 'b')
        self.main.apply_command('stop', source='web')
        self.assertEqual(self.main.last_motion, 's')
        self.assertEqual(self.main.control.mode, 'manual')
        self.assertEqual(self.main.nav.recovery_stage, 0)

    def test_stop_reasserts_zero_even_if_cached_output_is_already_stopped(self):
        for channel in self.main.motor_pwm:
            channel.value = 1000
        self.main.drive('s')
        self.assertEqual([channel.value for channel in self.main.motor_pwm], [0, 0, 0, 0])

    def test_auto_recovery_never_reverses_when_front_is_over_50cm(self):
        self.main.apply_command('auto', 55, 'web')
        self.main.nav.begin_recovery(self.now)
        self.main.front_control_cm = 75
        self.now += 25
        self.main.last_front = self.now
        self.iterate()
        self.assertEqual(self.main.last_motion, 's')
        self.assertEqual(self.main.nav.state, 'before_turn')

    def test_manual_reverse_still_ignores_front_distance(self):
        self.main.apply_command('b', 55, 'web')
        self.iterate()
        self.assertEqual(self.main.last_motion, 'b')

    def test_auto_resumes_after_reverse_timeout_when_later_reading_exceeds_50(self):
        self.main.apply_command('auto', 55, 'web')
        self.main.front_control_cm = 20
        self.iterate()
        self.now += 3000
        self.main.last_front = self.now
        self.iterate()
        self.assertEqual(self.main.nav.state, 'reverse_wait')
        self.assertIsNone(self.main.status_data()['error'])
        self.main.front_control_cm = 142.4
        self.main.front_cm = 142.4
        self.now += 25
        self.main.last_front = self.now
        self.iterate()
        self.assertEqual(self.main.nav.state, 'before_turn')
        self.assertEqual(self.main.last_motion, 's')
        self.now += 180
        self.main.last_front = self.now
        self.iterate()
        self.now += 25
        self.main.last_front = self.now
        self.iterate()
        self.assertEqual(self.main.last_motion, 'r')
        self.assertIsNone(self.main.nav.fault)

    def test_manual_timeout_reason_is_visible(self):
        self.main.apply_command('f', 55, 'mqtt')
        self.now += 651
        self.iterate()
        self.assertEqual(self.main.status_data()['reason'], 'Orden manual vencida')


class UnifiedMainTests(MainTests):
    source_file = pathlib.Path(__file__).resolve().parents[1] / 'firmware_esp32' / 'main.py'


class LightMainTests(MainTests):
    source_file = pathlib.Path(__file__).resolve().parents[1] / 'firmware_ligero' / 'app.py'

    def test_html_is_streamed_in_small_chunks(self):
        import io
        content = ('á' * 1000).encode()
        page = io.BytesIO(content)
        class Writer:
            def __init__(self):
                self.blocks = []
            def write(self, data):
                self.blocks.append(data)
            async def drain(self):
                await asyncio.sleep(0)
        writer = Writer()
        fake_os = types.SimpleNamespace(stat=lambda name: (0, 0, 0, 0, 0, 0, len(content)))
        with patch.object(self.main, 'os', fake_os), patch.object(self.main, 'open', return_value=page, create=True):
            asyncio.run(self.main.stream_page(writer))
        headers, body = b''.join(writer.blocks).split(b'\r\n\r\n', 1)
        self.assertIn(('Content-Length: ' + str(len(content))).encode(), headers)
        self.assertEqual(body, content)
        self.assertTrue(all(len(block) <= 512 for block in writer.blocks[1:]))
        self.assertTrue(page.closed)

    def test_missing_html_reports_missing_upload(self):
        class Writer:
            data = b''
            def write(self, data):
                self.data += data
        def missing(name):
            raise OSError('missing')
        self.main.os = types.SimpleNamespace(stat=missing)
        writer = Writer()
        asyncio.run(self.main.stream_page(writer))
        self.assertIn(b'500 Internal Server Error', writer.data)
        self.assertIn(b'Falta index.html', writer.data)


if __name__ == '__main__':
    unittest.main()
