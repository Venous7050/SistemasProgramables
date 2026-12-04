# MEOWGUARD — Sistemas Programables
# Integrantes: Mónica Moreno Torres (23241119) y Leonardo Gael Niño Cabrera (23240382)
# Archivo: mqtt_control.py
# Objetivo: Atender clientes MQTT locales y distribuir comandos y telemetría.

"""Basic local MQTT 3.1.1 broker; asynchronous, QoS0 control/telemetry.

No internet, retained storage, persistent sessions, authentication or TLS.
Use on the password-protected MEOWGUARD AP. Retained commands are ignored.
"""
try:
    import uasyncio as asyncio
except ImportError:
    import asyncio
import json

MAX_PACKET = 2048


def mqtt_string(value):
    data = value.encode() if isinstance(value, str) else value
    if len(data) > 65535:
        raise ValueError('MQTT string too long')
    return bytes((len(data) >> 8, len(data) & 255)) + data


def packet(header, body=b''):
    size = len(body)
    if size > MAX_PACKET:
        raise ValueError('MQTT packet too large')
    length = bytearray()
    while True:
        digit = size % 128
        size //= 128
        length.append(digit | (128 if size else 0))
        if not size:
            break
    return bytes((header,)) + bytes(length) + body


def read_string(body, offset=0):
    if offset + 2 > len(body):
        raise ValueError('MQTT string truncated')
    length = (body[offset] << 8) | body[offset + 1]
    end = offset + 2 + length
    if end > len(body):
        raise ValueError('MQTT string truncated')
    return body[offset + 2:end].decode(), end


def topic_matches(topic_filter, topic):
    filters, parts = topic_filter.split('/'), topic.split('/')
    for index, item in enumerate(filters):
        if item == '#':
            return index == len(filters) - 1
        if index >= len(parts) or (item != '+' and item != parts[index]):
            return False
    return len(filters) == len(parts)


async def read_exact(reader, count):
    data = bytearray()
    while len(data) < count:
        chunk = await reader.read(count - len(data))
        if not chunk:
            raise OSError('Cliente MQTT desconectado')
        data.extend(chunk)
    return bytes(data)


async def read_packet(reader):
    header = (await read_exact(reader, 1))[0]
    size, factor = 0, 1
    for _ in range(4):
        digit = (await read_exact(reader, 1))[0]
        size += (digit & 127) * factor
        if size > MAX_PACKET:
            raise ValueError('Paquete MQTT demasiado grande')
        if not digit & 128:
            return header, await read_exact(reader, size)
        factor *= 128
    raise ValueError('Longitud MQTT invalida')


def decode_command(header, body, config):
    if header >> 4 != 3 or header & 1:
        return None
    if header & 6:
        raise ValueError('Usar QoS 0 para publicar comandos')
    topic, offset = read_string(body)
    if topic not in (config.COMMAND_TOPIC, config.POWER_TOPIC):
        return None
    text = body[offset:].decode().strip()
    if topic == config.POWER_TOPIC:
        return None, text
    if text.startswith('{'):
        data = json.loads(text)
        if not isinstance(data, dict) or not set(data).issubset({'cmd', 'power'}):
            raise ValueError('JSON requiere cmd y/o power')
        if not data or ('cmd' in data and not isinstance(data['cmd'], str)):
            raise ValueError('Comando JSON invalido')
        return data.get('cmd'), data.get('power')
    return text, None


class LocalMQTT:
    def __init__(self, config, on_command, get_status, on_connection):
        self.config = config
        self.on_command = on_command
        self.get_status = get_status
        self.on_connection = on_connection
        self.clients = 0

    async def handle(self, reader, writer):
        connected = False
        telemetry = None
        lock = asyncio.Lock()
        subscriptions = set()

        async def send(data):
            async with lock:
                writer.write(data)
                await asyncio.wait_for(writer.drain(), 1)

        async def publish_status():
            while True:
                status = self.get_status()
                messages = (
                    (self.config.STATUS_TOPIC, json.dumps(status)),
                    (self.config.POWER_STATE_TOPIC, str(status['power'])),
                    (self.config.FRONT_TOPIC, json.dumps(status['front'])),
                    (self.config.BATTERY_TOPIC, json.dumps(status['battery']['voltage'])),
                )
                for topic, payload in messages:
                    if any(topic_matches(item, topic) for item in subscriptions):
                        await send(packet(48, mqtt_string(topic) + payload.encode()))
                await asyncio.sleep(0.5)

        async def telemetry_guard():
            try:
                await publish_status()
            except Exception:
                writer.close()

        try:
            header, body = await asyncio.wait_for(read_packet(reader), 3)
            protocol, offset = read_string(body)
            if header != 16 or protocol != 'MQTT' or len(body) < offset + 4 or body[offset] != 4:
                raise ValueError('Se requiere MQTT 3.1.1')
            flags = body[offset + 1]
            if flags & 1:
                raise ValueError('CONNECT invalido')
            keepalive = (body[offset + 2] << 8) | body[offset + 3]
            client_id, payload_offset = read_string(body, offset + 4)
            if not client_id or len(client_id) > 128:
                raise ValueError('Client-ID invalido')
            if flags & 4:
                raise ValueError('Desactivar Last Will en MQTT Dash')
            if flags & 128:
                _, payload_offset = read_string(body, payload_offset)
            if flags & 64:
                _, payload_offset = read_string(body, payload_offset)
            if payload_offset != len(body):
                raise ValueError('CONNECT payload invalido')
            await send(b'\x20\x02\x00\x00')
            connected = True
            self.clients += 1
            self.on_connection(self.clients, False)
            telemetry = asyncio.create_task(telemetry_guard())
            timeout = max(3, min(90, keepalive * 1.5)) if keepalive else 90
            while True:
                header, body = await asyncio.wait_for(read_packet(reader), timeout)
                if header == 130:
                    if len(body) < 5:
                        raise ValueError('SUBSCRIBE truncado')
                    offset = 2
                    grants = bytearray()
                    while offset < len(body):
                        topic, offset = read_string(body, offset)
                        if not topic or offset >= len(body) or body[offset] > 2:
                            raise ValueError('SUBSCRIBE invalido')
                        subscriptions.add(topic)
                        grants.append(0)
                        offset += 1
                        if len(subscriptions) > 16:
                            raise ValueError('Demasiadas suscripciones')
                    await send(packet(144, body[:2] + bytes(grants)))
                elif header == 162:
                    if len(body) < 4:
                        raise ValueError('UNSUBSCRIBE truncado')
                    offset = 2
                    while offset < len(body):
                        topic, offset = read_string(body, offset)
                        subscriptions.discard(topic)
                    await send(packet(176, body[:2]))
                elif header >> 4 == 3:
                    command = decode_command(header, body, self.config)
                    if command is not None:
                        self.on_command(*command)
                elif header == 192 and not body:
                    await send(b'\xd0\x00')
                elif header == 224 and not body:
                    break
                else:
                    raise ValueError('Paquete MQTT no soportado')
        except Exception as exc:
            print('MQTT:', str(exc))
        finally:
            if telemetry:
                telemetry.cancel()
                try:
                    await telemetry
                except (asyncio.CancelledError, Exception):
                    pass
            if connected:
                self.clients -= 1
                self.on_connection(self.clients, True)
            writer.close()
            try:
                await asyncio.wait_for(writer.wait_closed(), 1)
            except Exception:
                pass
