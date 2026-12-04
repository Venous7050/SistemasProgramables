# PROYECTO: MotoSOS
# MATERIA: Sistemas Programables
# INTEGRANTES:
# Alan Mauricio Martínez Coronado — 23240005
# Emmanuel Alejandro García Silva — 23240007
# Cristobal Guerrero Fernandez — 23240014
# OBJETIVO: Verificar firmware commands mediante pruebas automatizadas.
"""Callback real del firmware con GPIO/MQTT simulados, sin importar red ni sensores."""
import importlib.util
import json
import sys
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import Mock, patch

from tests.test_actuadores import FakePin
from tests.test_command_requests import MemoryReference
from servidor.command_requests import ProcesadorSolicitudes
from servidor import mqtt_bridge

FIRMWARE = Path(__file__).resolve().parents[2] / 'firmware'
sys.path.insert(0, str(FIRMWARE))
import config
from emergencias import GestorEmergencias


class TestFirmwareCommands(unittest.TestCase):
    def setUp(self):
        modules = {
            'machine': SimpleNamespace(Pin=FakePin, SoftI2C=Mock(), UART=Mock()),
            'ujson': json,
            'comunicaciones': SimpleNamespace(EnlaceMQTT=Mock()),
            'sensores': SimpleNamespace(MPU6050Sensor=Mock(), SensorPulsoMAX30102=Mock(),
                                       TemperaturaDHT=Mock()),
        }
        with patch.dict(sys.modules, modules):
            spec = importlib.util.spec_from_file_location('app_bajo_prueba', FIRMWARE / 'app.py')
            self.module = importlib.util.module_from_spec(spec)
            spec.loader.exec_module(self.module)
        self.app = self.module.MotoSOSApp.__new__(self.module.MotoSOSApp)
        self.app.salida = self.module.Actuadores()
        self.app.emergencia = GestorEmergencias()
        self.app.mqtt = Mock()
        self.app._manejar_evento = Mock()
        clock = patch.object(self.module.time, 'ticks_ms', return_value=1000, create=True)
        clock.start()
        self.addCleanup(clock.stop)

    def reportes(self):
        return [json.loads(call.args[1]) for call in self.app.mqtt.publicar.call_args_list]

    def test_callback_real_tres_actuadores_on_off_y_ack(self):
        for topic, name in ((config.TOP_BUZZER_CMD, 'buzzer'),
                            (config.TOP_VIBRADOR_CMD, 'vibrador'),
                            (config.TOP_VENTILADOR_CMD, 'ventilador')):
            for value in (b'ON', b'OFF'):
                self.app.mqtt.reset_mock()
                self.app._recibir_comando(topic, value)
                received, executed = self.reportes()
                self.assertEqual(received['estado'], 'RECIBIDO_ESP32')
                self.assertEqual(executed['estado'], 'EJECUTADO')
                self.assertEqual(executed['actuador'], name)
                self.assertEqual(executed['salida_gpio'], value == b'ON')

    def test_prioridad_seguridad_y_cancelacion_tardia(self):
        self.app.salida.activar_alerta()
        self.app._recibir_comando(config.TOP_BUZZER_CMD, b'OFF')
        self.assertEqual(self.reportes()[-1]['estado'], 'RECHAZADO')
        self.assertTrue(self.app.salida.buzzer.value())
        self.app.emergencia.actualizar(1.8, False, -5000)
        self.app._recibir_comando(config.TOP_CANCELAR_CMD, b'ON')
        self.assertEqual(self.reportes()[-1]['estado'], 'RECHAZADO')

    def test_payload_binario_invalido_no_interrumpe_loop(self):
        self.app._recibir_comando(config.TOP_BUZZER_CMD, b'\xff\xfe')
        self.assertEqual(self.reportes()[-1]['estado'], 'RECHAZADO')

    def test_gpio_sin_cambio_no_se_declara_ejecutado(self):
        self.app.salida.buzzer.value = Mock(return_value=0)
        self.app._recibir_comando(config.TOP_BUZZER_CMD, b'ON')
        self.assertEqual(self.reportes()[-1]['estado'], 'RECHAZADO')
        self.assertEqual(self.reportes()[-1]['motivo'], 'SALIDA_GPIO_NO_COINCIDE')

    def test_roundtrip_solicitud_mqtt_callback_y_estado_rtdb_simulados(self):
        now = 1800000000000
        root = MemoryReference({'usuarios': {'operador': {
            'activo': True, 'permisos': {'enviar_comandos': True},
        }}})
        request = {'timestamp': now, 'expira_en': now + 15000,
                   'comando': 'buzzer', 'valor': 'ON', 'estado': 'PENDIENTE'}
        target = root.child('solicitudes_comando/operador/uuid-prueba')
        target.set(request)
        mqtt_bridge.pendientes.clear()
        self.addCleanup(mqtt_bridge.pendientes.clear)

        def estado_mqtt(topic, payload):
            msg = SimpleNamespace(topic=topic.decode(), payload=payload.encode(), retain=False)
            mqtt_bridge.on_message(None, None, msg)
            return True

        self.app.mqtt.publicar.side_effect = estado_mqtt
        def publicar(nombre, valor):
            self.app._recibir_comando(config.TOP_BUZZER_CMD, valor.encode())
            return True

        processor = ProcesadorSolicitudes(
            root, publicar, {'buzzer': 'motosos/buzzer/cmd'}, reloj=lambda: now,
            obtener_usuario=lambda _: SimpleNamespace(disabled=False,
                                                       custom_claims={'motosos_active': True}),
        )
        processor.procesar('operador', 'uuid-prueba', request)
        delta_root = Mock()
        def actualizar(values):
            for path, value in values.items():
                root.child(path).set(value)
        delta_root.update.side_effect = actualizar
        self.assertTrue(mqtt_bridge.guardar_pendientes(delta_root))
        self.assertEqual(target.get()['estado'], 'PUBLICADO_MQTT')
        self.assertEqual(root.child('actuadores_estado/buzzer/estado').get(), 'EJECUTADO')
        self.assertTrue(root.child('actuadores_estado/buzzer/salida_gpio').get())
