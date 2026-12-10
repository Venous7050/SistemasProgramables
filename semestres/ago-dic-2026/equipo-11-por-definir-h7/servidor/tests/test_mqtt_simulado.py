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
# Archivo: servidor/tests/test_mqtt_simulado.py

import sys
import unittest
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from nautilus_server.application.adapters.vision.mqtt_simulado import (
    traducir_accion, paquete_intencion, validar_intencion, TOPIC_BASE, TOPIC_INTENCION
)


class SimulacionMQTTTest(unittest.TestCase):
    def test_aislado_firmware(self):
        self.assertTrue(TOPIC_INTENCION.startswith('nautilus/simulacion/v1/'))
        self.assertNotIn('/command/', TOPIC_INTENCION)
        self.assertFalse(TOPIC_BASE.startswith('nautilus/v1/'))

    def test_giros(self):
        self.assertGreater(traducir_accion('GIRAR_IZQUIERDA').motor_derecho,
                           traducir_accion('GIRAR_IZQUIERDA').motor_izquierdo)
        self.assertGreater(traducir_accion('GIRAR_DERECHA').motor_izquierdo,
                           traducir_accion('GIRAR_DERECHA').motor_derecho)

    def test_avance(self):
        a = traducir_accion('AVANZAR_SIMULADO')
        self.assertEqual((a.motor_izquierdo, a.motor_derecho), (30, 30))

    def test_recoleccion(self):
        a = traducir_accion('RECOLECTAR_SIMULADO')
        self.assertTrue(a.bomba_encendida and a.servo_abierto)
        self.assertEqual((a.motor_izquierdo, a.motor_derecho), (0, 0))

    def test_detener_default(self):
        for accion in ('DETENER', 'BUSCAR', 'ACCION_DESCONOCIDA'):
            a = traducir_accion(accion)
            self.assertEqual((a.motor_izquierdo, a.motor_derecho), (0, 0))
            self.assertFalse(a.bomba_encendida)
            self.assertFalse(a.hardware)

    def test_validacion_caducidad(self):
        data = paquete_intencion('AVANZAR_SIMULADO', 1)
        self.assertEqual(validar_intencion(data, now_ms=data['timestamp_ms']), 'AVANZAR_SIMULADO')
        with self.assertRaises(ValueError):
            validar_intencion(data, now_ms=data['timestamp_ms'] + 1300)

    def test_validacion_tipo_y_hardware(self):
        data = paquete_intencion('DETENER', 2)
        data['hardware'] = True
        with self.assertRaises(ValueError):
            validar_intencion(data)

    def test_no_acepta_ttl_grande(self):
        data = paquete_intencion('DETENER', 2)
        data['ttl_ms'] = 99999
        with self.assertRaises(ValueError):
            validar_intencion(data)

if __name__ == '__main__':
    unittest.main()
