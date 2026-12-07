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
# Archivo: firmware/hal/optical_level.py

"""Sharp GP2Y0A41SK0F por ADC1, adquisición cooperativa sin pausas."""
from core.optical_level import distance_from_voltage, fill_percent

_ADC1_PINS = (32, 33, 34, 35, 36, 39)


class OpticalLevelSensor:
    NOT_READY = 'NOT_READY'
    NEVER_READ = 'NEVER_READ'
    OK = 'OK'
    OUT_OF_RANGE = 'OUT_OF_RANGE'
    READ_ERROR = 'READ_ERROR'

    def __init__(self, pin, interval_ms=500, samples=10, sample_gap_ms=5,
                 warmup_ms=100, voltage_scale=1.0, empty_distance_cm=None, full_distance_cm=None,
                 adc=None, adc_factory=None, pin_factory=None, clock=None):
        self.pin = pin
        self._interval, self._samples, self._gap, self._warmup = interval_ms, samples, sample_gap_ms, warmup_ms
        self._empty, self._full = empty_distance_cm, full_distance_cm
        self._voltage_scale = voltage_scale
        self._adc, self._factory, self._pin_factory, self._clock = adc, adc_factory, pin_factory, clock
        self._owns_adc = adc is None
        self._initialized = False
        self._closed = False
        self._started_ms = self._last_attempt = self._last_sample_ms = None
        self._sum = 0
        self._count = 0
        self.last_voltage_v = None
        self.last_distance_cm = None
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
            raise RuntimeError('Sensor óptico cerrado; crear nueva instancia')
        if self._initialized:
            return
        if self._clock is None:
            import time
            self._clock = time
        half = (self._clock.ticks_add(0, -1) + 1) // 2
        if type(self.pin) is not int or self.pin not in _ADC1_PINS:
            raise ValueError('Sensor óptico requiere GPIO ADC1 de ESP32')
        if (type(self._samples) is not int or not 1 <= self._samples <= 100 or
                any(type(v) is not int or not 0 <= v < half
                    for v in (self._gap, self._warmup)) or
                type(self._interval) is not int or not 0 < self._interval < half):
            raise ValueError('Parámetros de adquisición óptica inválidos')
        if type(self._voltage_scale) not in (int, float) or not 1 <= self._voltage_scale <= 10:
            raise ValueError("Factor de divisor inválido")
        fill_percent(None, self._empty, self._full)
        try:
            if self._owns_adc:
                if self._factory is None or self._pin_factory is None:
                    from machine import ADC, Pin
                    self._factory = self._factory or ADC
                    self._pin_factory = self._pin_factory or Pin
                self._adc = self._factory(self._pin_factory(self.pin))
                self._adc.atten(self._factory.ATTN_11DB)
            if not callable(getattr(self._adc, 'read_uv', None)):
                raise ValueError('ADC requiere read_uv calibrado')
            self._started_ms = self._clock.ticks_ms()
            self._initialized = True
            self.last_status = self.NEVER_READ
        except BaseException:
            self.deinit()
            raise

    def _elapsed(self, now, then, interval):
        if then is None:
            return True
        elapsed = self._clock.ticks_diff(now, then)
        return elapsed < 0 or elapsed >= interval

    def _finish(self, status, error=None, voltage=None, distance=None):
        now = self._clock.ticks_ms()
        self.last_status, self.last_error = status, error
        self.last_measurement_ms = self._last_attempt = now
        self.measurement_count += 1
        self._count = self._sum = 0
        self._last_sample_ms = None
        if voltage is not None:
            self.last_voltage_v = voltage
        if distance is not None:
            self.last_distance_cm, self.last_valid_ms = distance, now

    def update(self):
        if not self._initialized:
            raise RuntimeError('Inicializar sensor óptico antes de leer')
        now = self._clock.ticks_ms()
        if not self._elapsed(now, self._started_ms, self._warmup):
            return None
        if not self._count and not self._elapsed(now, self._last_attempt, self._interval):
            return None
        if not self._elapsed(now, self._last_sample_ms, self._gap):
            return None
        try:
            uv = self._adc.read_uv()
            if type(uv) is not int or not 0 <= uv <= 3300000:
                raise ValueError('Voltaje ADC inválido')
            self._sum += uv
            self._count += 1
            self._last_sample_ms = self._clock.ticks_ms()
            if self._count < self._samples:
                return None
            voltage = self._sum / self._samples / 1000000 * self._voltage_scale
            distance = distance_from_voltage(voltage)
            if distance is None:
                self._finish(self.OUT_OF_RANGE, 'Voltaje fuera del rango del ajuste', voltage)
                return None
            self._finish(self.OK, voltage=voltage, distance=distance)
            return distance
        except (OSError, ValueError, TypeError, OverflowError) as error:
            self._finish(self.READ_ERROR, str(error))
            return None

    def age_ms(self):
        if self.last_valid_ms is None:
            return None
        age = self._clock.ticks_diff(self._clock.ticks_ms(), self.last_valid_ms)
        return age if age >= 0 else None

    def snapshot(self):
        current = self.last_distance_cm if self._initialized and self.last_status == self.OK else None
        return {'distance_cm': self.last_distance_cm, 'voltage_v': self.last_voltage_v,
                'fill_percent': fill_percent(current, self._empty, self._full),
                'status': self.last_status, 'error': self.last_error,
                'last_valid_ms': self.last_valid_ms, 'last_measurement_ms': self.last_measurement_ms,
                'age_ms': self.age_ms(), 'initialized': self._initialized}

    def deinit(self):
        self._initialized = False
        if self._closed:
            return
        if self._owns_adc and self._adc is not None:
            release = getattr(self._adc, 'deinit', None)
            if release is not None:
                release()
            self._adc = None
        self._closed = True

    def setup(self):
        self.init()

    def shutdown(self):
        self.deinit()
