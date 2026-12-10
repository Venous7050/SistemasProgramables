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
# Archivo: firmware/core/mqtt/client.py

"""Cliente MQTT 3.1.1 cooperativo compatible, sin esperas por PUBACK/SUBACK.

Sockets no bloqueantes, IPv4 numérica, buffers acotados y hasta cuatro lecturas
por vuelta. No se usa umqtt.simple: sus esperas QoS 1 pueden impedir atender
los plazos locales. Una reconexión siempre crea sesión limpia; no reenvía órdenes.
"""
import json
import socket
import select
import errno


_RETRY = tuple(getattr(errno, name, fallback) for name, fallback in (
    ("EAGAIN", 11), ("EWOULDBLOCK", 11), ("EINPROGRESS", 115), ("EALREADY", 114)))


def _word(value):
    return bytes((value >> 8, value & 255))


def _string(value):
    value = value.encode("utf-8") if isinstance(value, str) else value
    return _word(len(value)) + value


def _packet(header, body=b""):
    size = len(body)
    encoded = bytearray((header,))
    while True:
        part = size % 128
        size //= 128
        encoded.append(part | (128 if size else 0))
        if not size:
            break
    return bytes(encoded) + body


class MQTTClient:
    def __init__(self, host, port, client_id, device_id, user, password, clock,
                 keepalive=30, max_json=1024, timeout_ms=2000, max_pending=24,
                 socket_factory=None):
        parts = host.split(".")
        if len(parts) != 4 or any(not p.isdigit() or not 0 <= int(p) <= 255 for p in parts):
            raise ValueError("MQTT_HOST requiere IPv4 numérica")
        if not 1 <= port <= 65535 or not 2 <= keepalive <= 65535:
            raise ValueError("puerto/keepalive")
        self.host, self.port = host, port
        self.client_id, self.device_id = client_id, device_id
        self.user, self.password = user, password
        self.clock, self.keepalive = clock, keepalive
        self.max_json, self.timeout = max_json, timeout_ms
        self.max_pending = max_pending
        self.factory = socket_factory or socket.socket
        self.sock = None
        self.phase = "DISCONNECTED"
        self.rx = bytearray()
        self.tx = []
        self.pending = {}
        self.identifier = 0
        self.on_message = lambda *args: None
        self.started = None
        self.last_ping = None
        self.ping_sent = None
        self.subscription_id = None

    @property
    def connected(self):
        return self.phase == "READY"

    def _next_id(self):
        self.identifier = self.identifier % 65535 + 1
        return self.identifier

    def _queue(self, frame):
        if len(self.tx) >= self.max_pending or sum(len(item) for item in self.tx) + len(frame) > 8192:
            raise OSError("MQTT queue full")
        self.tx.append(frame)

    def connect(self):
        self.close()
        self.sock = self.factory(socket.AF_INET, socket.SOCK_STREAM)
        self.sock.setblocking(False)
        self.phase = "TCP"
        self.started = self.clock.ticks_ms()
        try:
            self.sock.connect((self.host, self.port))
        except OSError as error:
            if not error.args or error.args[0] not in _RETRY:
                self.close()
                raise

    def _hello(self):
        topic = "nautilus/v1/" + self.device_id + "/status"
        # clean session + will QoS1 + will retain; user/password sólo si existen.
        flags = 2 | 4 | 8 | 32
        payload = _string(self.client_id) + _string(topic) + _string('{"schema":1,"online":false}')
        if self.user:
            flags |= 128
            payload += _string(self.user)
        if self.password:
            if not self.user:
                raise ValueError("password requiere user")
            flags |= 64
            payload += _string(self.password)
        self._queue(_packet(0x10, _string("MQTT") + bytes((4, flags)) + _word(self.keepalive) + payload))
        self.phase = "CONNACK"

    def publish(self, topic, payload, qos=0, retain=False):
        if not self.connected:
            raise OSError("MQTT disconnected")
        if qos not in (0, 1):
            raise ValueError("QoS")
        payload = json.dumps(payload).encode("utf-8")
        if len(payload) > self.max_json:
            raise ValueError("JSON too large")
        body = _string(topic)
        identifier = None
        if qos:
            if len(self.pending) >= self.max_pending:
                raise OSError("MQTT unacknowledged limit")
            identifier = self._next_id()
            body += _word(identifier)
        self._queue(_packet(0x30 | (qos << 1) | int(retain), body + payload))
        if identifier is not None:
            self.pending[identifier] = self.clock.ticks_ms()

    def _handle(self, header, body):
        kind = header >> 4
        if self.phase == "CONNACK":
            if header != 0x20 or body != b"\x00\x00":
                raise OSError("CONNACK rejected")
            self.subscription_id = self._next_id()
            topic = "nautilus/v1/" + self.device_id + "/command/+"
            self._queue(_packet(0x82, _word(self.subscription_id) + _string(topic) + b"\x01"))
            self.phase = "SUBACK"
            return
        if kind == 9 and self.phase == "SUBACK":
            if header != 0x90 or body != _word(self.subscription_id) + b"\x01":
                raise OSError("SUBACK rejected")
            self.phase = "READY"
            self.last_ping = self.clock.ticks_ms()
        elif kind == 3 and self.phase in ("SUBACK", "READY"):
            qos = (header >> 1) & 3
            if len(body) < 2 or qos > 1:
                raise OSError("bad PUBLISH")
            size = body[0] * 256 + body[1]
            end = 2 + size
            if len(body) < end + (2 if qos else 0):
                raise OSError("bad PUBLISH length")
            topic = body[2:end]
            if qos:
                identifier = body[end:end + 2]
                if identifier == b"\x00\x00":
                    raise OSError("bad packet id")
                self._queue(_packet(0x40, identifier))
                end += 2
            payload = body[end:]
            if len(payload) > self.max_json:
                raise OSError("JSON too large")
            self.on_message(topic, payload, bool(header & 1), qos)
        elif header == 0x40 and len(body) == 2:
            self.pending.pop(body[0] * 256 + body[1], None)
        elif header == 0xD0 and not body:
            self.ping_sent = None
        else:
            raise OSError("unexpected MQTT packet")

    def _frames(self):
        for _ in range(4):
            if len(self.rx) < 2:
                return
            length, multiplier, end = 0, 1, None
            for index in range(1, min(len(self.rx), 5)):
                digit = self.rx[index]
                length += (digit & 127) * multiplier
                if not digit & 128:
                    end = index + 1
                    break
                multiplier *= 128
            if end is None:
                if len(self.rx) >= 5:
                    raise OSError("bad MQTT remaining length")
                return
            if length > self.max_json + 256:
                raise OSError("MQTT frame too large")
            if len(self.rx) < end + length:
                return
            header = self.rx[0]
            body = bytes(self.rx[end:end + length])
            # MicroPython no admite borrar elementos/porciones de bytearray.
            # Conservar también un posible siguiente paquete aún incompleto.
            self.rx = self.rx[end + length:]
            self._handle(header, body)

    def poll(self):
        if self.sock is None:
            return
        try:
            now = self.clock.ticks_ms()
            if self.phase != "READY" and self.clock.ticks_diff(now, self.started) >= self.timeout:
                raise OSError("MQTT handshake timeout ({}; {}:{})".format(
                    self.phase, self.host, self.port))
            if self.phase == "TCP":
                poller = select.poll()
                poller.register(self.sock, select.POLLOUT)
                if not poller.poll(0):
                    return
                self._hello()
            for _ in range(4):
                try:
                    data = self.sock.recv(256)
                except OSError as error:
                    if error.args and error.args[0] in _RETRY:
                        break
                    raise
                if data == b"":
                    raise OSError("MQTT EOF")
                if data is None:
                    break
                self.rx.extend(data)
                if len(self.rx) > self.max_json + 512:
                    raise OSError("MQTT receive buffer full")
                self._frames()
            self._frames()
            if self.connected:
                if self.ping_sent is not None and self.clock.ticks_diff(now, self.ping_sent) >= self.timeout:
                    raise OSError("MQTT ping timeout")
                if self.ping_sent is None and self.clock.ticks_diff(now, self.last_ping) >= self.keepalive * 500:
                    self._queue(b"\xc0\x00")
                    self.ping_sent = self.last_ping = now
                if any(self.clock.ticks_diff(now, sent) >= self.timeout for sent in self.pending.values()):
                    raise OSError("MQTT PUBACK timeout")
            for _ in range(4):
                if not self.tx:
                    break
                try:
                    sent = self.sock.send(self.tx[0])
                except OSError as error:
                    if not error.args or error.args[0] not in _RETRY:
                        raise
                    sent = 0
                if sent:
                    self.tx[0] = self.tx[0][sent:]
                    if not self.tx[0]:
                        self.tx.pop(0)
                else:
                    break
        except Exception:
            self.close()
            raise

    def close(self):
        self.phase = "DISCONNECTED"
        sock, self.sock = self.sock, None
        if sock is not None:
            try:
                sock.close()
            except OSError:
                pass
        self.tx = []
        self.rx = bytearray()
        self.pending = {}
        self.ping_sent = None
