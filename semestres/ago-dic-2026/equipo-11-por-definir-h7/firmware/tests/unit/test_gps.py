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
# Archivo: firmware/tests/unit/test_gps.py

import unittest
from unittest.mock import patch
import config
from core.gps import parse_gga
from core.components import create_gps
from core.mqtt.serializer import telemetry
from hal.gps import GPSSensor


def sentence(body):
    checksum = 0
    for char in body:
        checksum ^= ord(char)
    return ('${}*{:02X}\r\n'.format(body, checksum)).encode()


class Clock:
    now = 10
    def ticks_ms(self): return self.now
    def ticks_diff(self, a, b): return a - b


class UART:
    def __init__(self, data=b''):
        self.data = data
        self.closed = False
        self.fail = False
    def any(self):
        if self.fail: raise OSError('UART')
        return len(self.data)
    def read(self, count):
        result, self.data = self.data[:count], self.data[count:]
        return result
    def deinit(self): self.closed = True


GGA = 'GPGGA,123519,4807.038,N,01131.000,E,1,08,0.9,545.4,M,46.9,M,,'
NO_FIX = 'GNGGA,123520,,,,,0,00,99.99,,,,,,'


class GPSTest(unittest.TestCase):
    def test_parse_valid_and_no_fix(self):
        sample = parse_gga(sentence(GGA).strip())
        self.assertAlmostEqual(sample['latitude_deg'], 48.1173)
        self.assertAlmostEqual(sample['longitude_deg'], 11.5166666667)
        self.assertEqual(sample['altitude_m'], 545.4)
        self.assertFalse(parse_gga(sentence(NO_FIX).strip())['fix'])
        south = GGA.replace('4807.038,N,01131.000,E', '4807.038,S,01131.000,W')
        self.assertLess(parse_gga(sentence(south).strip())['longitude_deg'], 0)

    def test_rejects_bad_checksum_and_coordinates(self):
        with self.assertRaises(ValueError): parse_gga(sentence(GGA).strip()[:-2] + b'00')
        for coord in ('4860.000,N', '9000.001,N', '4807.038,X', 'nan,N'):
            with self.assertRaises(ValueError):
                parse_gga(sentence(GGA.replace('4807.038,N', coord)).strip())
        self.assertIsNone(parse_gga(sentence('GPRMC,123,V').strip()))

    def test_partial_bounded_recovery_and_no_fix(self):
        uart = UART(sentence(GGA) + sentence(NO_FIX))
        clock = Clock()
        gps = GPSSensor(uart=uart, clock=clock, max_bytes_per_update=12)
        gps.setup()
        while uart.data:
            gps.update()
        self.assertEqual(gps.measurement_count, 2)
        self.assertEqual(gps.last_status, gps.NO_FIX)
        self.assertIsNotNone(gps.last_sample)
        self.assertFalse(telemetry(gps, 'gps', 0)['valid'])
        self.assertEqual(telemetry(gps, 'gps', 0)['error'], 'no_fix')
        uart.data = b'$' + b'x' * 150 + b'\n' + sentence(GGA)
        while uart.data: gps.update()
        self.assertEqual(gps.last_status, gps.OK)
        self.assertTrue(telemetry(gps, 'gps', 1)['fix'])
        clock.now = 20
        self.assertEqual(gps.age_ms(), 10)
        gps.shutdown()
        self.assertFalse(uart.closed)

    def test_io_error_and_owned_uart(self):
        uart = UART()
        gps = GPSSensor(rx_pin=34, tx_pin=14, clock=Clock(), uart_factory=lambda *a, **kw: uart,
                        pin_factory=lambda p: p)
        gps.setup()
        uart.fail = True
        gps.update()
        self.assertEqual(gps.last_status, gps.READ_ERROR)
        gps.shutdown()
        gps.shutdown()
        self.assertTrue(uart.closed)

    def test_pin_collision(self):
        for name in ('GPS_RX_PIN', 'GPS_TX_PIN'):
            with patch.object(config, name, config.IMU_SDA_PIN):
                with self.assertRaises(ValueError): create_gps()

    def test_owned_uart_receives_both_pins(self):
        calls = []
        def factory(*args, **kwargs):
            calls.append((args, kwargs))
            return UART()
        gps = GPSSensor(rx_pin=13, tx_pin=14, clock=Clock(), uart_factory=factory,
                        pin_factory=lambda pin: pin)
        gps.setup()
        self.assertEqual(calls[0][1]['rx'], 13)
        self.assertEqual(calls[0][1]['tx'], 14)
        gps.shutdown()
        with self.assertRaises(ValueError):
            GPSSensor(rx_pin=13, tx_pin=13, clock=Clock()).setup()
