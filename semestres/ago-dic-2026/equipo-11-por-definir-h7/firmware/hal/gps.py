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
# Archivo: firmware/hal/gps.py

"""Recepción cooperativa UART de NMEA GGA, sin esperar un fix."""
from core.gps import parse_gga

_OUTPUT_PINS = (4, 13, 14, 16, 17, 18, 19, 21, 22, 23, 25, 26, 27, 32, 33)
_INPUT_PINS = (4, 13, 14, 16, 17, 18, 19, 21, 22, 23, 25, 26, 27, 32, 33, 34, 35, 36, 39)


class GPSSensor:
    NOT_READY = 'NOT_READY'
    NEVER_READ = 'NEVER_READ'
    OK = 'OK'
    NO_FIX = 'NO_FIX'
    INVALID_DATA = 'INVALID_DATA'
    READ_ERROR = 'READ_ERROR'

    def __init__(self, rx_pin=None, tx_pin=None, uart_id=2, baudrate=9600, max_bytes_per_update=256,
                 max_sentence_bytes=120, uart=None, uart_factory=None, pin_factory=None, clock=None):
        self.rx_pin, self.tx_pin, self._id, self._baud = rx_pin, tx_pin, uart_id, baudrate
        self._budget, self._max_sentence = max_bytes_per_update, max_sentence_bytes
        self._uart, self._factory, self._pin_factory = uart, uart_factory, pin_factory
        self._owns_uart = uart is None
        self._clock = clock
        self._buffer = bytearray()
        self._collecting = False
        self._initialized = False
        self._closed = False
        self.last_sample = None
        self.last_valid_ms = None
        self.last_measurement_ms = None
        self.last_status = self.NOT_READY
        self.last_error = None
        self.measurement_count = 0

    @property
    def is_initialized(self):
        return self._initialized

    def init(self):
        if self._closed:
            raise RuntimeError('GPS cerrado; crear una nueva instancia')
        if self._initialized:
            return
        if self._clock is None:
            import time
            self._clock = time
        if self._owns_uart and (type(self.rx_pin) is not int or self.rx_pin not in _INPUT_PINS):
            raise ValueError('Configurar GPIO RX válido para DevKitC V4')
        if self._owns_uart and (type(self.tx_pin) is not int or self.tx_pin not in _OUTPUT_PINS
                                or self.tx_pin == self.rx_pin):
            raise ValueError('Configurar GPIO TX distinto y válido para DevKitC V4')
        if type(self._id) is not int or self._id not in (1, 2):
            raise ValueError('UART debe ser 1 o 2; UART0 está reservado')
        if type(self._baud) is not int or self._baud <= 0:
            raise ValueError('Baudrate inválido')
        if (type(self._budget) is not int or not 1 <= self._budget <= 2048 or
                type(self._max_sentence) is not int or not 16 <= self._max_sentence <= 512):
            raise ValueError('Límites de recepción inválidos')
        if self._owns_uart:
            if self._factory is None or self._pin_factory is None:
                from machine import UART, Pin
                self._factory = self._factory or UART
                self._pin_factory = self._pin_factory or Pin
            self._uart = self._factory(self._id, baudrate=self._baud, rx=self._pin_factory(self.rx_pin),
                                       tx=self._pin_factory(self.tx_pin), timeout=0, timeout_char=0,
                                       rxbuf=2048)
        self._initialized = True
        self.last_status = self.NEVER_READ

    def _record(self, status, sample=None, error=None):
        self.last_status, self.last_error = status, error
        self.last_measurement_ms = self._clock.ticks_ms()
        self.measurement_count += 1
        if sample is not None and sample['fix']:
            self.last_sample = sample
            self.last_valid_ms = self.last_measurement_ms

    def update(self):
        if not self._initialized:
            raise RuntimeError('Inicializar GPS antes de leer')
        try:
            available = self._uart.any()
            data = self._uart.read(min(available, self._budget)) if available else None
        except OSError as error:
            self._buffer = bytearray()
            self._collecting = False
            self._record(self.READ_ERROR, error=str(error))
            return None
        result = None
        for byte in data or b'':
            if byte == 36:
                self._buffer = bytearray(b'$')
                self._collecting = True
            elif self._collecting and byte == 10:
                line = bytes(self._buffer).rstrip(b'\r')
                self._collecting = False
                self._buffer = bytearray()
                try:
                    sample = parse_gga(line)
                    if sample is not None:
                        self._record(self.OK if sample['fix'] else self.NO_FIX, sample)
                        result = sample
                except (ValueError, TypeError, OverflowError) as error:
                    result = None
                    self._record(self.INVALID_DATA, error=str(error))
            elif self._collecting:
                self._buffer.append(byte)
                if len(self._buffer) > self._max_sentence:
                    self._collecting = False
                    self._buffer = bytearray()
                    result = None
                    self._record(self.INVALID_DATA, error='Sentencia demasiado larga')
        return result

    def age_ms(self):
        if self.last_valid_ms is None:
            return None
        age = self._clock.ticks_diff(self._clock.ticks_ms(), self.last_valid_ms)
        return age if age >= 0 else None

    def deinit(self):
        self._initialized = False
        if self._closed:
            return
        if self._owns_uart and self._uart is not None:
            self._uart.deinit()
            self._uart = None
        self._closed = True

    def setup(self):
        self.init()

    def shutdown(self):
        self.deinit()
