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
# Archivo: servidor/tests/test_fase6_seguridad.py

"""Validaciones sin red ni hardware. Ejecutar desde la raiz NAUTILUS."""
import sys
import time
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from nautilus_server.application.adapters.vision.mqtt_simulado import (
    TOPIC_INTENCION, TOPIC_ESTADO, traducir_accion, validar_intencion,
)


class SeguridadFase6(unittest.TestCase):
    def test_topics_completamente_separados(self):
        self.assertTrue(TOPIC_INTENCION.startswith('nautilus/simulacion/v1/'))
        self.assertTrue(TOPIC_ESTADO.startswith('nautilus/simulacion/v1/'))
        self.assertNotIn('/command/', TOPIC_INTENCION)
        self.assertNotIn('/command/', TOPIC_ESTADO)

    def test_accion_desconocida_falla_en_detencion(self):
        estado = traducir_accion('ORDEN_NO_PERMITIDA')
        self.assertEqual((estado.motor_izquierdo, estado.motor_derecho), (0, 0))
        self.assertFalse(estado.bomba_encendida)
        self.assertFalse(estado.servo_abierto)

    def test_giro_y_avance_no_activan_recoleccion(self):
        for accion in ('GIRAR_IZQUIERDA', 'GIRAR_DERECHA', 'AVANZAR_SIMULADO'):
            with self.subTest(accion=accion):
                estado = traducir_accion(accion)
                self.assertFalse(estado.servo_abierto)
                self.assertFalse(estado.bomba_encendida)

    def test_recoleccion_sin_propulsion(self):
        estado = traducir_accion('RECOLECTAR_SIMULADO')
        self.assertEqual((estado.motor_izquierdo, estado.motor_derecho), (0, 0))
        self.assertTrue(estado.servo_abierto)
        self.assertTrue(estado.bomba_encendida)

    def test_rechaza_mensajes_fisicos_futuros_y_caducados(self):
        now = int(time.time()*1000)
        base = {'simulacion': True, 'hardware': False, 'accion': 'AVANZAR_SIMULADO',
                'seq': 1, 'timestamp_ms': now, 'ttl_ms': 1200}
        for cambio in ({'hardware': True}, {'simulacion': False},
                       {'timestamp_ms': now-5000}, {'timestamp_ms': now+5000},
                       {'ttl_ms': 5000}, {'seq': -1}):
            with self.subTest(cambio=cambio), self.assertRaises(ValueError):
                validar_intencion({**base, **cambio}, now_ms=now)

    def test_paquete_no_contiene_actuacion_fisica(self):
        for accion in ('DETENER', 'BUSCAR', 'GIRAR_IZQUIERDA', 'GIRAR_DERECHA',
                       'AVANZAR_SIMULADO', 'RECOLECTAR_SIMULADO'):
            est = traducir_accion(accion)
            self.assertTrue(est.simulacion)
            self.assertFalse(est.hardware)


if __name__ == '__main__':
    unittest.main()
