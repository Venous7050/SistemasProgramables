# MEOWGUARD — Sistemas Programables
# Integrantes: Mónica Moreno Torres (23241119) y Leonardo Gael Niño Cabrera (23240382)
# Archivo: test_mqtt.py
# Objetivo: Verificar mediante pruebas automatizadas los comportamientos descritos en este módulo.

import sys as _sys, pathlib as _pl
_sys.path[:0] = [str(_pl.Path(__file__).resolve().parents[1]), str(_pl.Path(__file__).resolve().parents[2] / 'firebase')]
import asyncio
import unittest
import mqtt_config as config
from mqtt_control import LocalMQTT, packet, mqtt_string, decode_command, read_packet, topic_matches


class ProtocolTests(unittest.TestCase):
    def test_plain_and_json_commands(self):
        self.assertEqual(decode_command(48, mqtt_string(config.COMMAND_TOPIC) + b'f', config), ('f', None))
        self.assertEqual(decode_command(48, mqtt_string(config.COMMAND_TOPIC) + b'{"cmd":"r","power":60}', config), ('r', 60))

    def test_power_topic(self):
        self.assertEqual(decode_command(48, mqtt_string(config.POWER_TOPIC) + b'65', config), (None, '65'))

    def test_retained_commands_are_ignored(self):
        self.assertIsNone(decode_command(49, mqtt_string(config.COMMAND_TOPIC) + b'auto', config))

    def test_other_topics_cannot_command_motors(self):
        self.assertIsNone(decode_command(48, mqtt_string('unrelated') + b'f', config))

    def test_bad_json_or_qos_rejected(self):
        for header, payload in ((50, b'f'), (48, b'{"other":1}'), (48, b'{"cmd":null}'), (48, b'{}')):
            with self.assertRaises(ValueError):
                decode_command(header, mqtt_string(config.COMMAND_TOPIC) + payload, config)

    def test_wildcard_subscriptions(self):
        self.assertTrue(topic_matches(config.PREFIX + '/#', config.STATUS_TOPIC))
        self.assertTrue(topic_matches('meowguard/+/status', config.STATUS_TOPIC))
        self.assertFalse(topic_matches(config.PREFIX + '/front', config.STATUS_TOPIC))


class BrokerTests(unittest.IsolatedAsyncioTestCase):
    async def asyncSetUp(self):
        self.commands = []
        self.connections = []
        self.broker = LocalMQTT(config, lambda *args: self.commands.append(args),
                                lambda: {'power': 55, 'front': 100, 'battery': {'voltage': 7.8}},
                                lambda *args: self.connections.append(args))
        self.server = await asyncio.start_server(self.broker.handle, '127.0.0.1', 0)
        port = self.server.sockets[0].getsockname()[1]
        self.reader, self.writer = await asyncio.open_connection('127.0.0.1', port)
        connect = mqtt_string('MQTT') + b'\x04\x02\x00\x0a' + mqtt_string('test-dash')
        self.writer.write(packet(16, connect))
        await self.writer.drain()
        self.assertEqual(await self.receive(), (32, b'\x00\x00'))

    async def receive(self):
        return await asyncio.wait_for(read_packet(self.reader), 2)

    async def asyncTearDown(self):
        self.writer.close()
        await self.writer.wait_closed()
        for _ in range(20):
            if self.broker.clients == 0:
                break
            await asyncio.sleep(0.01)
        self.server.close()
        await self.server.wait_closed()

    async def test_live_control_ping_power_and_retained_ignored(self):
        self.writer.write(packet(48, mqtt_string(config.COMMAND_TOPIC) + b'f'))
        self.writer.write(packet(49, mqtt_string(config.COMMAND_TOPIC) + b'auto'))
        self.writer.write(packet(48, mqtt_string(config.POWER_TOPIC) + b'65'))
        self.writer.write(b'\xc0\x00')
        await self.writer.drain()
        self.assertEqual(await self.receive(), (208, b''))
        self.assertEqual(self.commands, [('f', None), (None, '65')])

    async def test_subscription_telemetry_and_unsubscribe(self):
        self.writer.write(packet(130, b'\x00\x01' + mqtt_string(config.POWER_STATE_TOPIC) + b'\x00'))
        await self.writer.drain()
        self.assertEqual(await self.receive(), (144, b'\x00\x01\x00'))
        self.assertEqual(await self.receive(), (48, mqtt_string(config.POWER_STATE_TOPIC) + b'55'))
        self.writer.write(packet(162, b'\x00\x02' + mqtt_string(config.POWER_STATE_TOPIC)))
        await self.writer.drain()
        self.assertEqual(await self.receive(), (176, b'\x00\x02'))

    async def test_explicit_disconnect_notifies_controller(self):
        self.writer.write(b'\xe0\x00')
        await self.writer.drain()
        self.assertEqual(await asyncio.wait_for(self.reader.read(), 2), b'')
        self.assertIn((0, True), self.connections)

    async def test_fragmented_control_packet(self):
        data = packet(48, mqtt_string(config.COMMAND_TOPIC) + b'stop')
        for byte in data:
            self.writer.write(bytes((byte,)))
            await self.writer.drain()
            await asyncio.sleep(0)
        self.writer.write(b'\xc0\x00')
        await self.writer.drain()
        self.assertEqual(await self.receive(), (208, b''))
        self.assertEqual(self.commands, [('stop', None)])

    async def test_packet_with_multibyte_length(self):
        reader = asyncio.StreamReader()
        payload = b'x' * 200
        reader.feed_data(packet(48, payload))
        reader.feed_eof()
        self.assertEqual(await read_packet(reader), (48, payload))


if __name__ == '__main__':
    unittest.main()
