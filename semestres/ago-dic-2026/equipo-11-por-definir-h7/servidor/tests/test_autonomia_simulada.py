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
# Archivo: servidor/tests/test_autonomia_simulada.py

import sys
import unittest
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from nautilus_server.application.adapters.vision.autonomia_simulada import AutonomiaSimulada
from nautilus_server.application.adapters.vision.detection import Mancha

class AutonomiaTest(unittest.TestCase):
    def test_bloqueo_por_defecto(self):
        x=AutonomiaSimulada().actualizar([Mancha(.9,10,10,30,30,'izquierda')],640,480)
        self.assertEqual((x.estado,x.accion,x.actuadores_reales), ('BLOQUEADO','DETENER',False))
    def test_prioridad_manual(self):
        x=AutonomiaSimulada().actualizar([],640,480,obstaculos_libres=True,control_manual=True)
        self.assertEqual(x.accion,'DETENER')
    def test_sin_enlace(self):
        x=AutonomiaSimulada().actualizar([],640,480,obstaculos_libres=True,enlace_ok=False)
        self.assertEqual(x.accion,'DETENER')
    def test_confirmacion_y_giro(self):
        m=[Mancha(.9,10,10,40,40,'izquierda')]
        a=AutonomiaSimulada()
        for _ in range(2): self.assertEqual(a.actualizar(m,640,480,obstaculos_libres=True).accion,'DETENER')
        self.assertEqual(a.actualizar(m,640,480,obstaculos_libres=True).accion,'GIRAR_IZQUIERDA')
    def test_centro_y_proximidad(self):
        m=[Mancha(.9,300,10,340,50,'centro')]
        a=AutonomiaSimulada(confirmaciones=1)
        self.assertEqual(a.actualizar(m,640,480,obstaculos_libres=True).accion,'AVANZAR_SIMULADO')
        self.assertEqual(a.actualizar(m,640,480,obstaculos_libres=True,proximidad_simulada=True).accion,'RECOLECTAR_SIMULADO')
    def test_perdida_objetivo(self):
        m=[Mancha(.8,300,10,340,40,'centro')]
        a=AutonomiaSimulada(confirmaciones=1, perdida=2)
        a.actualizar(m,640,480,obstaculos_libres=True)
        self.assertEqual(a.actualizar([],640,480,obstaculos_libres=True).estado,'VERIFICANDO')
        self.assertEqual(a.actualizar([],640,480,obstaculos_libres=True).estado,'BUSCANDO')
    def test_invalid_size(self):
        with self.assertRaises(ValueError): AutonomiaSimulada().actualizar([],0,640)
if __name__ == '__main__': unittest.main()
