# PROYECTO: MotoSOS
# MATERIA: Sistemas Programables
# INTEGRANTES:
# Alan Mauricio Martínez Coronado — 23240005
# Emmanuel Alejandro García Silva — 23240007
# Cristobal Guerrero Fernandez — 23240014
# OBJETIVO: Verificar startup mediante pruebas automatizadas.
"""Identificacion y parada segura sin arrancar procesos, red o hardware."""
import json
from pathlib import Path
import tempfile
import threading
import time
import unittest
from unittest.mock import patch

from servidor import arranque
from servidor.lifecycle import ServiceLifecycle, close_listener


class TestStartup(unittest.TestCase):
    def test_parada_sse_bloqueada_respeta_limite(self):
        from unittest.mock import Mock
        event = threading.Event()
        listener = Mock()
        listener.close.side_effect = lambda: event.wait(1)
        self.assertFalse(close_listener(listener, timeout=.02))
        event.set()
    def test_no_confunde_thonny_ni_otro_proyecto_con_servicios_motosos(self):
        web = arranque.ROOT.parent / 'interfaz'
        good = {'pid': 1, 'parent': 0, 'name': 'python.exe', 'cmd': f'"{arranque.ROOT}/.venv/Scripts/python.exe" -m servidor.mqtt_bridge'}
        self.assertTrue(arranque.matches(good, 'mqtt_bridge', web))
        self.assertFalse(arranque.matches({**good, 'cmd': 'C:/Thonny/python.exe -m servidor.mqtt_bridge'}, 'mqtt_bridge', web))
        self.assertFalse(arranque.matches({**good, 'cmd': good['cmd'].replace(str(arranque.ROOT), str(arranque.ROOT) + '_backup')}, 'mqtt_bridge', web))
        self.assertFalse(arranque.matches({**good, 'cmd': good['cmd'].replace('mqtt_bridge', 'mqtt_bridge_fake')}, 'mqtt_bridge', web))

    def test_lanzador_y_trabajador_venv_no_son_instancias_duplicadas(self):
        web = arranque.ROOT.parent / 'interfaz'
        command = f'"{arranque.ROOT}/.venv/Scripts/python.exe" -m servidor.mqtt_bridge'
        inventory = [{'pid': 1, 'parent': 0, 'name': 'python.exe', 'cmd': command}, {'pid': 2, 'parent': 1, 'name': 'python.exe', 'cmd': command}]
        self.assertEqual(len(arranque.groups('mqtt_bridge', web, inventory)), 1)
        self.assertEqual(len(arranque.groups('mqtt_bridge', web, inventory + [{**inventory[0], 'pid': 3}])), 2)

    def test_estado_viejo_o_de_otro_pid_no_da_servicio_por_conectado(self):
        web = arranque.ROOT.parent / 'interfaz'
        inventory = [{'pid': 1, 'parent': 0, 'name': 'python.exe', 'cmd': f'{arranque.ROOT}/.venv/Scripts/python.exe -m servidor.mqtt_bridge'}]
        state = dict(pid=999, actualizado=time.time() * 1000, mqtt=True, firebase=True, estado='CONECTADO')
        with patch.object(arranque, 'read_json', return_value=state):
            self.assertFalse(arranque.health('mqtt_bridge', web, 8765, 5173, inventory)[0])

    def test_parada_por_archivo_y_estado_atomico(self):
        with tempfile.TemporaryDirectory() as directory, patch('servidor.lifecycle.signal.signal'):
            stop = Path(directory) / 'stop'
            status = Path(directory) / 'status.json'
            with patch.dict('os.environ', {'MOTOSOS_STOP_FILE': str(stop), 'MOTOSOS_STATUS_FILE': str(status)}):
                event = threading.Event()
                life = ServiceLifecycle('test', event)
                life.report('CONECTADO', mqtt=True, firebase=True)
                self.assertEqual(json.loads(status.read_text())['service'], 'test')
                stop.write_text('STOP')
                self.assertTrue(event.wait(1))


if __name__ == '__main__':
    unittest.main()
