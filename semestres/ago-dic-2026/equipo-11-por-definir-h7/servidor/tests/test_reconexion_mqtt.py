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
# Archivo: servidor/tests/test_reconexion_mqtt.py

import sys
import unittest
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from nautilus_server.application.adapters.vision.mqtt_simulado import (
    ControlSesiones, paquete_intencion, validar_intencion, TOPIC_INTENCION, TOPIC_ESTADO
)


class ReconexionSeguraTest(unittest.TestCase):
    ID_1 = 'a' * 32
    ID_2 = 'b' * 32

    def mensaje(self, accion='DETENER', seq=1, sesion=None):
        p = paquete_intencion(accion, seq, session_id=sesion or self.ID_1)
        validar_intencion(p)
        return p

    def test_reinicio_yolo_admite_secuencia_nueva(self):
        control = ControlSesiones()
        self.assertTrue(control.aceptar(self.mensaje(seq=800)))
        self.assertTrue(control.aceptar(self.mensaje(seq=1, sesion=self.ID_2)))

    def test_repetido_misma_sesion_se_rechaza(self):
        control = ControlSesiones()
        self.assertTrue(control.aceptar(self.mensaje(seq=1)))
        self.assertFalse(control.aceptar(self.mensaje(seq=1)))
        with self.assertRaises(ValueError):
            self.mensaje(seq=0)

    def test_sesion_antigua_no_vuelve_tras_reinicio(self):
        control = ControlSesiones()
        self.assertTrue(control.aceptar(self.mensaje(seq=90)))
        self.assertTrue(control.aceptar(self.mensaje(seq=1, sesion=self.ID_2)))
        self.assertFalse(control.aceptar(self.mensaje(seq=91)))

    def test_sesion_invalida_rechazada(self):
        control = ControlSesiones()
        p = self.mensaje()
        p['session_id'] = 'no-es-uuid'
        with self.assertRaises(ValueError):
            control.aceptar(p)

    def test_ttl_caduco_rechazado(self):
        p = self.mensaje()
        with self.assertRaises(ValueError):
            validar_intencion(p, now_ms=p['timestamp_ms'] + 1300)

    def test_canales_aislados(self):
        self.assertTrue(TOPIC_INTENCION.startswith('nautilus/simulacion/'))
        self.assertTrue(TOPIC_ESTADO.startswith('nautilus/simulacion/'))
        self.assertNotIn('command/', TOPIC_INTENCION)


if __name__ == '__main__':
    unittest.main()
