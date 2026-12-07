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
# Archivo: servidor/tests/unit/test_adapters.py

import unittest
from types import SimpleNamespace
from unittest.mock import Mock
from threading import Event, RLock
from nautilus_server.config import Settings
from nautilus_server.adapters.mqtt.command_publisher import MQTTCommandPublisher
from nautilus_server.adapters.console.command_input import CommandInput


class AdapterTests(unittest.TestCase):
    def test_publish_qos_retain_and_offline_rejection(self):
        client = Mock()
        client.publish.return_value.rc = 0
        transport = SimpleNamespace(client=client, connected=Event(), settings=Settings(), lock=RLock())
        publisher = MQTTCommandPublisher(transport)
        with self.assertRaises(ConnectionError):
            publisher.publish_command("dev", "pump", dict(schema=1))
        client.publish.assert_not_called()
        transport.connected.set()
        publisher.publish_command("dev", "pump", dict(schema=1))
        self.assertEqual(client.publish.call_args.kwargs, dict(qos=1, retain=False))
        self.assertEqual(client.publish.call_args.args[0], "nautilus/v1/dev/command/pump")

    def test_console_parses_manual_commands(self):
        service, output = Mock(), Mock()
        service.send.return_value = "cmd"
        console = CommandInput(service, "dev", output)
        for command in ("propulsion 30 70 500", "stop", "pump on 5000", "pump off", "servo closed"):
            self.assertTrue(console.execute(command))
        self.assertEqual(service.send.call_count, 5)
        self.assertEqual(service.send.call_args.args, ("dev", "servo"))
        self.assertFalse(console.execute("quit"))
        with self.assertRaises(ValueError):
            console.execute("unknown")

    def test_paho_callbacks_v2_resubscribe_and_fresh_client(self):
        try:
            import paho.mqtt.client
        except ImportError:
            self.skipTest("Instalar servidor/requirements.txt para Paho")
        from nautilus_server.adapters.mqtt.client import MQTTClient
        factory, output = Mock(), Mock()
        client = Mock()
        factory.return_value = client
        transport = MQTTClient(Settings(), output, factory)
        self.assertEqual(factory.call_args.kwargs["callback_api_version"].name, "VERSION2")
        self.assertFalse(factory.call_args.kwargs["reconnect_on_failure"])
        client.subscribe.return_value = (0, 1)
        success = SimpleNamespace(is_failure=False)
        transport._on_connect(client, None, None, success, None)
        self.assertEqual(len(client.subscribe.call_args.args[0]), 4)
        self.assertFalse(transport.connected.is_set())
        transport._on_subscribe(client, None, 1, [success] * 4, None)
        self.assertTrue(transport.connected.is_set())
        transport._on_disconnect(client, None, None, 1, None)
        self.assertFalse(transport.connected.is_set())
        transport._new_client()
        self.assertEqual(factory.call_count, 2)

    def test_console_numeric_servo_and_off(self):
        service = Mock()
        service.send.return_value = "servo-test"
        console = CommandInput(service, "dev", Mock())
        console.execute("servo 90")
        service.send.assert_called_with("dev", "servo", angle_deg=90.0)
        console.execute("servo off")
        service.send.assert_called_with("dev", "servo", enabled=False)
