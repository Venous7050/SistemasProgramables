# MEOWGUARD — Sistemas Programables
# Integrantes: Mónica Moreno Torres (23241119) y Leonardo Gael Niño Cabrera (23240382)
# Archivo: firebase_sync.py
# Objetivo: Intercambiar telemetría y órdenes con Firebase por HTTPS sin bloquear el control principal.

"""Firebase REST in a worker thread; motor control stays on the main loop.

No network I/O while holding a shared lock. The worker never touches GPIOs.
HTTPS verifies the server certificate using the bundled GTS Root R1.
"""
import json
import time
import socket
import gc
try:
    import _thread as firebase_thread
except ImportError:
    firebase_thread = None
from control import parse_power

FIREBASE_DIRECTIONS = {'adelante': 'f', 'atras': 'b', 'atrás': 'b',
                       'izquierda': 'l', 'derecha': 'r', 'detenido': 'stop',
                       'parar': 'stop', 'stop': 'stop', 'automatico': 'auto',
                       'automático': 'auto', 'manual': 'manual',
                       'f': 'f', 'b': 'b', 'l': 'l', 'r': 'r', 's': 'stop', 'auto': 'auto'}


def firebase_ticks_ms():
    return time.ticks_ms() if hasattr(time, 'ticks_ms') else int(time.monotonic() * 1000)


def firebase_ticks_diff(a, b):
    return time.ticks_diff(a, b) if hasattr(time, 'ticks_diff') else a - b


def firebase_sleep_ms(value):
    if hasattr(time, 'sleep_ms'):
        time.sleep_ms(value)
    else:
        time.sleep(value / 1000)


def firebase_unix_ms():
    offset = 946684800 if time.gmtime(0)[0] == 2000 else 0
    return int((time.time() + offset) * 1000)


def firebase_quote(value):
    allowed = b'ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789-._~'
    return ''.join(chr(byte) if byte in allowed else '%%%02X' % byte for byte in value.encode())


def firebase_read_exact(stream, size):
    data = bytearray()
    while len(data) < size:
        chunk = stream.read(size - len(data))
        if not chunk:
            raise OSError('Respuesta HTTP incompleta')
        data.extend(chunk)
    return bytes(data)


def firebase_read_line(stream):
    line = bytearray()
    while not line.endswith(b'\r\n'):
        line.extend(firebase_read_exact(stream, 1))
        if len(line) > 8192:
            raise ValueError('Linea HTTP demasiado grande')
    return bytes(line[:-2])


def firebase_read_body(stream, fields, limit=4096):
    data = bytearray()
    if fields.get(b'transfer-encoding', b'').lower() == b'chunked':
        while True:
            size = int(firebase_read_line(stream).split(b';', 1)[0], 16)
            if not size:
                for _ in range(32):
                    if not firebase_read_line(stream):
                        return bytes(data)
                raise ValueError('Demasiados trailers HTTP')
            if size < 0 or len(data) + size > limit:
                raise ValueError('Respuesta Firebase demasiado grande')
            data.extend(firebase_read_exact(stream, size))
            if firebase_read_exact(stream, 2) != b'\r\n':
                raise ValueError('Chunk HTTP invalido')
    length = int(fields[b'content-length']) if b'content-length' in fields else None
    if length is not None and not 0 <= length <= limit:
        raise ValueError('Respuesta Firebase demasiado grande')
    while length is None or len(data) < length:
        chunk = stream.read(min(512, length - len(data)) if length is not None else 512)
        if not chunk:
            break
        data.extend(chunk)
        if len(data) > limit:
            raise ValueError('Respuesta Firebase demasiado grande')
    if length is not None and len(data) != length:
        raise OSError('Cuerpo HTTP incompleto')
    return bytes(data)


class FirebaseCommandGate:
    def __init__(self, max_age_ms=2000):
        self.max_age_ms = max_age_ms
        self.reset()

    def reset(self):
        self.armed = False
        self.previous = None
        self.seen_ids = []

    def observe(self, data, now_ms):
        if data is None:
            signature = None
            parsed = None
        else:
            node = {'direccion': data} if isinstance(data, str) else data
            if not isinstance(node, dict):
                raise ValueError('Firebase motores requiere objeto o direccion de texto')
            direction = node.get('direccion', 'detenido')
            if not isinstance(direction, str) or direction.lower().strip() not in FIREBASE_DIRECTIONS:
                raise ValueError('Direccion Firebase desconocida')
            command = FIREBASE_DIRECTIONS[direction.lower().strip()]
            power = None if 'potencia' not in node else parse_power(node['potencia'])
            command_id = node.get('id')
            if command_id is not None and (isinstance(command_id, bool) or not isinstance(command_id, (str, int))):
                raise ValueError('El id de orden debe ser texto o entero')
            timestamp = node.get('timestamp_ms')
            if timestamp is not None and (isinstance(timestamp, bool) or not isinstance(timestamp, (int, float))):
                raise ValueError('timestamp_ms debe ser numerico')
            signature = (command, power, command_id, timestamp)
            parsed = (command, power)
        if not self.armed:
            self.armed = True
            self.previous = signature
            if signature is not None and signature[2] is not None:
                self.seen_ids.append(signature[2])
            return None  # Never execute an old direction stored before boot/reconnect.
        if signature == self.previous:
            return None
        self.previous = signature
        if signature is None:
            return ('stop', None)
        if signature[2] is not None:
            if signature[2] in self.seen_ids:
                return None
            self.seen_ids.append(signature[2])
            self.seen_ids = self.seen_ids[-32:]
        if signature[3] is not None:
            age = now_ms - signature[3]
            if age > self.max_age_ms or age < -10000:
                return None
        return parsed


def firebase_sensor_payload(status, collision_cm):
    names = {'f': 'adelante', 'b': 'atras', 'l': 'izquierda', 'r': 'derecha', 's': 'detenido'}
    return {'ultrasonico': {'distancia_cm': status['front'], 'lectura': status['front_state'],
                            'listo': status['ready']},
            'infrarrojos': {'habilitados': False},
            'bateria': {'voltaje': status['battery']['voltage'],
                        'porcentaje': status['battery']['percent'], 'estado': status['battery']['state']},
            'vehiculo': {'modo': status['mode'], 'potencia': status['power'],
                         'salida': names[status['motion']], 'estado': status['state'],
                         'motivo': status['reason'], 'umbral_colision_cm': collision_cm,
                         'umbral_activo_cm': status['front_limit_cm']},
            'actualizado_ms': {'.sv': 'timestamp'}}


class FirebaseHTTPS:
    def __init__(self, config):
        gc.collect()
        import ssl
        import binascii
        from firebase_ca import CA_PEM
        self.config = config
        url = config.FIREBASE_URL.rstrip('/')
        if not url.startswith('https://'):
            raise ValueError('Firebase requiere URL https://')
        self.host = url[8:]
        if not self.host or any(char in self.host for char in '/:@?#\r\n'):
            raise ValueError('Usar la URL raiz de Realtime Database')
        self.context = ssl.SSLContext(ssl.PROTOCOL_TLS_CLIENT)
        self.context.verify_mode = ssl.CERT_REQUIRED
        pem_body = ''.join(line for line in CA_PEM.splitlines() if not line.startswith('-----'))
        self.context.load_verify_locations(cadata=binascii.a2b_base64(pem_body))

    def ensure_clock(self):
        if time.gmtime()[0] < 2025:
            try:
                import ntptime
                ntptime.settime()
            except Exception:
                raise ValueError('Ajustar fecha del ESP32 para verificar TLS (NTP/RTC)')

    def request(self, method, path, payload=None):
        if not path.endswith('.json') or any(char in path for char in '?\r\n'):
            raise ValueError('Ruta Firebase invalida')
        self.ensure_clock()
        query = []
        if self.config.FIREBASE_AUTH_TOKEN:
            query.append('auth=' + firebase_quote(self.config.FIREBASE_AUTH_TOKEN))
        if method == 'PATCH':
            query.append('print=silent')
        target = '/' + path.lstrip('/') + ('?' + '&'.join(query) if query else '')
        body = b'' if payload is None else json.dumps(payload).encode()
        request = (method + ' ' + target + ' HTTP/1.1\r\nHost: ' + self.host +
                   '\r\nContent-Type: application/json\r\nConnection: close\r\nContent-Length: ' +
                   str(len(body)) + '\r\n\r\n').encode() + body
        raw = None
        stream = None
        try:
            addresses = socket.getaddrinfo(self.host, 443, 0, socket.SOCK_STREAM)
            last_error = None
            for family, kind, protocol, _, address in addresses[:4]:
                try:
                    raw = socket.socket(family, kind, protocol)
                    raw.settimeout(self.config.FIREBASE_TIMEOUT_S)
                    raw.connect(address)
                    stream = self.context.wrap_socket(raw, server_hostname=self.host)
                    break
                except Exception as exc:
                    last_error = exc
                    if raw is not None:
                        raw.close()
                    raw = None
            if stream is None:
                raise OSError('Conexion Firebase fallida: ' + str(last_error))
            sent = 0
            while sent < len(request):
                count = stream.write(request[sent:])
                if not count:
                    raise OSError('Conexion HTTPS cerrada')
                sent += count
            headers = bytearray()
            while not headers.endswith(b'\r\n\r\n'):
                chunk = stream.read(1)
                if not chunk:
                    raise OSError('Respuesta HTTP incompleta')
                headers.extend(chunk)
                if len(headers) > 8192:
                    raise ValueError('Cabeceras HTTP demasiado grandes')
            lines = bytes(headers).split(b'\r\n')
            code = int(lines[0].split()[1])
            fields = {}
            for line in lines[1:]:
                if b':' in line:
                    key, value = line.split(b':', 1)
                    fields[key.lower()] = value.strip()
            if code not in (200, 204):
                raise OSError('Firebase HTTP ' + str(code) + '; revisar autenticacion y reglas')
            if code == 204:
                return None
            data = firebase_read_body(stream, fields)
            return json.loads(data.decode()) if data else None
        finally:
            if stream is not None:
                stream.close()
            elif raw is not None:
                raw.close()


class FirebaseBridge:
    def __init__(self, config, collision_cm, client_factory=FirebaseHTTPS):
        self.config, self.collision_cm = config, collision_cm
        self.client_factory = client_factory
        self.lock = firebase_thread.allocate_lock() if firebase_thread else None
        self.network_ready = False
        self.snapshot = None
        self.pending = None
        self.info = {'state': 'waiting_wifi', 'error': None}
        self.started = False
        self.running = False
        self.gate = FirebaseCommandGate(config.FIREBASE_MAX_COMMAND_AGE_MS)

    def _set(self, state, error=None):
        with self.lock:
            self.info = {'state': state, 'error': error}
            if state != 'connected':
                self.pending = None

    def start(self):
        if self.started:
            return
        if firebase_thread is None:
            self.info = {'state': 'error', 'error': 'MicroPython requiere _thread para Firebase'}
            return
        self.running = True
        if hasattr(firebase_thread, 'stack_size'):
            try:
                firebase_thread.stack_size(12288)
            except (ValueError, RuntimeError):
                pass
        try:
            firebase_thread.start_new_thread(self._worker, ())
            self.started = True
        except Exception:
            self.running = False
            self._set('error', 'Sin recursos para iniciar el hilo de Firebase')
            raise

    def update(self, network_ready, snapshot):
        if self.lock is None:
            return
        with self.lock:
            self.network_ready, self.snapshot = network_ready, snapshot

    def poll(self):
        if self.lock is None:
            return self.info, None
        with self.lock:
            info, command = self.info, self.pending
            self.pending = None
        return info, command

    def _cycle(self, client, upload_due):
        with self.lock:
            snapshot = self.snapshot
        command = None
        received = None
        if self.config.FIREBASE_READ_COMMANDS:
            data = client.request('GET', self.config.FIREBASE_COMMAND_PATH)
            received = firebase_ticks_ms()
            command = self.gate.observe(data, firebase_unix_ms())
        if upload_due and snapshot is not None:
            client.request('PATCH', self.config.FIREBASE_SENSOR_PATH,
                           firebase_sensor_payload(snapshot, self.collision_cm))
        with self.lock:
            self.info = {'state': 'connected', 'error': None}
            if command is not None:
                self.pending = command, received

    def _worker(self):
        client = None
        last_upload = None
        while self.running:
            with self.lock:
                ready = self.network_ready
            if not ready:
                self.gate.reset()
                self._set('waiting_wifi')
                firebase_sleep_ms(250)
                continue
            try:
                if client is None:
                    gc.collect()
                    client = self.client_factory(self.config)
                now = firebase_ticks_ms()
                due = last_upload is None or firebase_ticks_diff(now, last_upload) >= self.config.FIREBASE_UPLOAD_MS
                self._cycle(client, due)
                if due:
                    last_upload = firebase_ticks_ms()
                gc.collect()
                firebase_sleep_ms(self.config.FIREBASE_POLL_MS)
            except Exception as exc:
                self.gate.reset()
                self._set('error', str(exc))
                client = None
                gc.collect()
                firebase_sleep_ms(1000)
