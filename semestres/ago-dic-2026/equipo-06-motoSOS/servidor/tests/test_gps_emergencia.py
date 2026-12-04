# PROYECTO: MotoSOS
# MATERIA: Sistemas Programables
# INTEGRANTES:
# Alan Mauricio Martínez Coronado — 23240005
# Emmanuel Alejandro García Silva — 23240007
# Cristobal Guerrero Fernandez — 23240014
# OBJETIVO: Comprobar parsing NMEA y transiciones de la FSM sin hardware.
import os
import sys
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(__file__))), 'firmware'))
from gps_motosos import GPSNMEA
from emergencias import GestorEmergencias


def nmea(cuerpo):
    raw = cuerpo.encode('ascii')
    suma = 0
    for c in raw:
        suma ^= c
    return b'$' + raw + b'*' + ('%02X' % suma).encode('ascii') + b'\r\n'


class TestGPS(unittest.TestCase):
    def test_distingue_uart_activa_de_nmea_invalido(self):
        g = GPSNMEA()
        g.feed(b'bytes corruptos\n', 1000)
        self.assertEqual(g.estado(1000)['estado_receptor'], 'UART_DATOS_SIN_NMEA')
        self.assertTrue(g.estado(1000)['recibe_uart'])
        self.assertFalse(g.estado(1000)['recibe_nmea'])
        self.assertEqual(g.estado(7000)['estado_receptor'], 'UART_SIN_DATOS')
    def test_no_reutiliza_fix_tras_coordenadas_invalidas(self):
        g = GPSNMEA()
        g.feed(nmea('GPRMC,123519,A,2109.0000,N,10135.0000,W,0,0,301026,,,'), 1000)
        g.feed(nmea('GPRMC,123520,A,2109.0000,W,10135.0000,W,0,0,301026,,,'), 2000)
        self.assertFalse(g.estado(2000)['fix'])
        self.assertIsNotNone(g.estado(2000)['ultima_latitud'])

    def test_perdida_uart_invalida_fix_y_gsv_no_renueva_adquisicion(self):
        g = GPSNMEA()
        g.feed(nmea('GPRMC,123519,A,2109.0000,S,10135.0000,E,0,0,301026,,,'), 1000)
        self.assertLess(g.estado(1000)['latitud'], 0)
        self.assertGreater(g.estado(1000)['longitud'], 0)
        self.assertFalse(g.estado(7000)['fix'])
        g.feed(nmea('GPGSV,1,1,00'), 32000)
        self.assertFalse(g.estado(32000)['fix'])

    def test_gngga_parcial(self):
        g = GPSNMEA(vencimiento_ms=30000)
        m = nmea('GNGGA,123519,2110.0000,N,10140.0000,W,1,08,0.8,12.3,M,0,M,,')
        g.feed(m[:13], 1000)
        assert not g.estado(1000)['fix']
        g.feed(m[13:], 1000)
        estado = g.estado(1000)
        self.assertTrue(estado['fix'])
        self.assertEqual(estado['satelites'], 8)
        self.assertAlmostEqual(estado['latitud'], 21.1666667, places=5)
        self.assertAlmostEqual(estado['longitud'], -101.6666667, places=5)

    def test_rmc_y_fix_caducado(self):
        g = GPSNMEA(vencimiento_ms=10000)
        g.feed(nmea('GPRMC,123519,A,2109.0000,N,10135.0000,W,0,0,301026,,,'), 2000)
        self.assertTrue(g.estado(3000)['fix'])
        self.assertFalse(g.estado(17000)['fix'])
        self.assertEqual(g.estado(17000)['estado'], 'CADUCADO')
        self.assertAlmostEqual(g.estado(17000)['ultima_latitud'], 21.15)
        self.assertEqual(g.ubicacion(17000), 'Esperando fix GPS...')

    def test_checksum_mal(self):
        g = GPSNMEA()
        g.feed(b'$GPGGA,123519,2110.0000,N,10140.0000,W,1,08,0.8*00\n', 1)
        self.assertFalse(g.estado(1)['fix'])
        self.assertEqual(g.estado(1)['checksum_invalidos'], 1)

    def test_no_fix_pese_a_recibir_tramas(self):
        g = GPSNMEA()
        g.feed(nmea('GPGGA,123519,,,,,0,00,99.9,,,,,,'), 5)
        self.assertEqual(g.estado(5)['estado'], 'SIN_FIX')
        self.assertFalse(g.estado(5)['fix'])

    def test_gsa_gsv_y_fecha_utc_amplian_diagnostico(self):
        g = GPSNMEA()
        g.feed(nmea('GPGSV,1,1,04,01,40,083,42,02,17,308,35,03,13,172,30,04,09,252,28'), 10)
        g.feed(nmea('GPGSA,A,3,01,02,03,04,,,,,,,,,1.5,0.8,1.2'), 10)
        g.feed(nmea('GPRMC,123519,A,2109.0000,N,10135.0000,W,0,0,301026,,,'), 10)
        estado = g.estado(10)
        self.assertTrue(estado['fix'])
        self.assertEqual(estado['satelites_visibles'], 4)
        self.assertEqual(estado['satelites_en_uso'], 4)
        self.assertEqual(estado['tipo_fix'], 3)
        self.assertEqual(estado['fecha_hora_utc'], '2026-10-30T12:35:19Z')
        self.assertEqual(estado['estado_receptor'], 'FIX_VALIDO')


class TestEmergencias(unittest.TestCase):
    def test_cancelacion_tardia_no_evade_confirmacion(self):
        f = GestorEmergencias()
        f.actualizar(1.8, False, 100)
        self.assertIsNone(f.cancelar_remoto(5100))
        self.assertEqual(f.actualizar(1.0, False, 5100), 'EMERGENCIA_CONFIRMADA')
    def test_impacto_cancelacion_remota(self):
        f = GestorEmergencias()
        self.assertEqual(f.actualizar(1.7, False, 1000), 'IMPACTO_DETECTADO')
        self.assertIsNone(f.actualizar(1.0, False, 3200))
        self.assertEqual(f.cancelar_remoto(3300), 'FALSA ALARMA: CANCELADA POR APP')
        self.assertFalse(f.pendiente)
        self.assertIsNone(f.actualizar(1.7, False, 3500))
        f.actualizar(1.0, False, 7000)
        self.assertEqual(f.actualizar(1.7, False, 7100), 'IMPACTO_DETECTADO')

    def test_confirmacion_5seg_y_rearme(self):
        f = GestorEmergencias()
        self.assertEqual(f.actualizar(1.8, False, 100), 'IMPACTO_DETECTADO')
        self.assertIsNone(f.actualizar(0.9, False, 5099))
        self.assertEqual(f.actualizar(0.9, False, 5100), 'EMERGENCIA_CONFIRMADA')
        self.assertIsNone(f.actualizar(2.0, False, 6000))
        f.actualizar(1.0, False, 21000)
        self.assertEqual(f.actualizar(1.8, False, 21200), 'IMPACTO_DETECTADO')

    def test_cancelacion_fisica(self):
        f = GestorEmergencias()
        f.actualizar(1.8, False, 100)
        self.assertEqual(f.actualizar(1.8, True, 400),
                         'FALSA ALARMA: CANCELADA POR EL PILOTO')


if __name__ == '__main__':
    unittest.main()
