# PROYECTO: MotoSOS
# MATERIA: Sistemas Programables
# INTEGRANTES:
# Alan Mauricio Martínez Coronado — 23240005
# Emmanuel Alejandro García Silva — 23240007
# Cristobal Guerrero Fernandez — 23240014
# OBJETIVO: Verificar comunicaciones mediante pruebas automatizadas.
"""Reconexion del firmware sin red, GPIO ni comandos reales."""
import importlib.util
import sys
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import Mock, patch


class TestReconexionWifi(unittest.TestCase):
    def setUp(self):
        self.wlan = Mock()
        self.wlan.isconnected.return_value = False
        self.wlan.status.return_value = 1001
        self.config = SimpleNamespace(
            REINTENTO_WIFI_MS=10000, TIMEOUT_WIFI_MS=30000,
            REINTENTO_MQTT_MS=5000,
        )
        # Reproducir un puerto que NO exporta network.STAT_CONNECTING.
        modules = {
            'network': SimpleNamespace(STA_IF=0, WLAN=lambda _: self.wlan),
            'umqtt': SimpleNamespace(),
            'umqtt.simple': SimpleNamespace(MQTTClient=Mock()),
            'config': self.config,
            'config_local': SimpleNamespace(WIFI_SSID='test', WIFI_PASSWORD='test'),
        }
        spec = importlib.util.spec_from_file_location(
            'comunicaciones_prueba', Path(__file__).parents[2] / 'firmware/comunicaciones.py')
        module = importlib.util.module_from_spec(spec)
        with patch.dict(sys.modules, modules):
            spec.loader.exec_module(module)
        self.link = module.EnlaceMQTT(Mock())

    def test_no_reconfigura_asociacion_en_curso_sin_constante_network(self):
        for now in (0, 10000, 20000):
            self.link.actualizar(now)
        self.wlan.connect.assert_called_once()
        self.wlan.disconnect.assert_not_called()

    def test_intento_bloqueado_se_cierra_antes_de_reintentar(self):
        for now in (0, 10000, 20000, 30000):
            self.link.actualizar(now)
        self.wlan.disconnect.assert_called_once()
        self.assertEqual(self.wlan.connect.call_count, 1)
        self.link.actualizar(40000)
        self.assertEqual(self.wlan.connect.call_count, 2)

    def test_error_controlador_no_deja_reintentos_bloqueados(self):
        self.wlan.connect.side_effect = [OSError('Wifi Internal State Error'), None]
        self.link.actualizar(0)
        self.wlan.disconnect.assert_called_once()
        self.link.actualizar(10000)
        self.assertEqual(self.wlan.connect.call_count, 2)
        self.assertEqual(self.link.inicio_wifi, 10000)

    def test_rechazo_de_autenticacion_no_se_oculta_como_conexion_en_curso(self):
        self.link.actualizar(0)
        self.wlan.status.return_value = 15
        self.link.actualizar(10000)
        self.wlan.disconnect.assert_called_once()
        self.assertIsNone(self.link.inicio_wifi)
        self.link.actualizar(20000)
        self.assertEqual(self.wlan.connect.call_count, 2)

    def test_reconexion_wifi_cierra_socket_mqtt_y_recupera_suscripciones(self):
        old_client = Mock()
        self.link.cliente = old_client
        self.link.conectado = True
        self.link.actualizar(0)
        old_client.disconnect.assert_called_once()
        self.assertFalse(self.link.conectado)
        self.wlan.isconnected.return_value = True
        self.link._conectar_mqtt = Mock()
        self.link.actualizar(500)
        self.link._conectar_mqtt.assert_called_once()
        self.assertIsNone(self.link.inicio_wifi)


if __name__ == '__main__':
    unittest.main()
