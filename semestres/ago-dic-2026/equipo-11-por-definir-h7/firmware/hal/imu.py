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
# Archivo: firmware/hal/imu.py

"""MPU6050: accel g, gyro deg/s, inclinación deg y temperatura C.

Convención inicial casco X proa, Y babor, Z arriba (sistema derecho).
El acelerómetro estima inclinación respecto a gravedad, distorsionada por
aceleración dinámica. Sin magnetómetro no hay rumbo absoluto ni yaw sin deriva.
"""

from math import atan2, sqrt, pi
from lib.MPU6050 import MPU6050, ACCEL_RANGES, GYRO_RANGES
from core.clock import sleep_ms
from core.log import log

# DevKitC V4 clásica: salidas aptas para I2C, excluyendo flash/UART0/strapping.
_I2C_PINS = (4, 13, 14, 16, 17, 18, 19, 21, 22, 23, 25, 26, 27, 32, 33)
_AXES = ("x", "y", "z")


def _finite(value):
    return type(value) in (int, float) and -float("inf") < value < float("inf")


class IMUSensor:
    NOT_READY = "NOT_READY"
    NEVER_READ = "NEVER_READ"
    OK = "OK"
    READ_ERROR = "READ_ERROR"
    INVALID_DATA = "INVALID_DATA"

    def __init__(self, sda_pin=None, scl_pin=None, frequency_hz=100000,
                 address=0x68, sample_interval_ms=100, accel_range_g=2,
                 gyro_range_dps=250, axis_map=(1, 2, 3), bus=None,
                 i2c_timeout_us=10000, i2c_attempts=3,
                 calibration_samples=100, calibration_interval_ms=10,
                 calibration_min_valid_percent=90, clock=None,
                 pin_factory=None, bus_factory=None, driver_factory=None,
                 sleep=None, expected_who_am_i=0x68):
        self._sda_pin = sda_pin
        self._scl_pin = scl_pin
        self._frequency = frequency_hz
        self._address = address
        self._expected_who_am_i = expected_who_am_i
        self._interval = sample_interval_ms
        self._accel_range = accel_range_g
        self._gyro_range = gyro_range_dps
        self._axis_map = axis_map
        self._bus = bus
        self._owns_bus = bus is None
        self._timeout = i2c_timeout_us
        self._attempts = i2c_attempts
        self._calibration_samples = calibration_samples
        self._calibration_interval = calibration_interval_ms
        self._calibration_min_valid = calibration_min_valid_percent
        self._clock = clock
        self._pin_factory = pin_factory
        self._bus_factory = bus_factory
        self._driver_factory = driver_factory or MPU6050
        self._sleep = sleep or sleep_ms
        self._driver = None
        self._offsets = (0, 0, 0)
        self._initialized = False
        self._closed = False
        self._last_attempt = None
        self.last_sample = None
        self.last_valid_ms = None
        self.last_measurement_ms = None
        self.last_status = self.NOT_READY
        self.last_error = None
        self.measurement_count = 0
        self.calibration_valid_samples = 0

    @property
    def is_initialized(self):
        return self._initialized

    @property
    def gyro_offsets(self):
        return dict(zip(_AXES, self._offsets))

    @property
    def detected_addresses(self):
        return self._driver.detected_addresses if self._driver is not None else ()

    @property
    def who_am_i(self):
        return self._driver.who_am_i if self._driver is not None else None

    def _validate(self):
        if self._owns_bus or self._sda_pin is not None or self._scl_pin is not None:
            if (type(self._sda_pin) is not int or self._sda_pin not in _I2C_PINS
                    or type(self._scl_pin) is not int or self._scl_pin not in _I2C_PINS
                    or self._sda_pin == self._scl_pin):
                raise ValueError("Configurar SDA/SCL distintos y válidos para DevKitC V4")
        if type(self._address) is not int or self._address not in (0x68, 0x69):
            raise ValueError("Dirección IMU debe ser 0x68 o 0x69")
        if type(self._expected_who_am_i) is not int or not 0 <= self._expected_who_am_i <= 255:
            raise ValueError("Identificador WHO_AM_I debe ser un byte")
        if type(self._frequency) is not int or not 0 < self._frequency <= 400000:
            raise ValueError("Frecuencia I2C debe estar entre 1 y 400000 Hz")
        if type(self._timeout) is not int or self._timeout <= 0:
            raise ValueError("Timeout I2C debe ser positivo")
        if type(self._attempts) is not int or not 1 <= self._attempts <= 3:
            raise ValueError("Configurar entre 1 y 3 intentos I2C")
        if type(self._accel_range) is not int or self._accel_range not in ACCEL_RANGES:
            raise ValueError("Rango acelerómetro: 2/4/8/16 g")
        if type(self._gyro_range) is not int or self._gyro_range not in GYRO_RANGES:
            raise ValueError("Rango giroscopio: 250/500/1000/2000 deg/s")
        half = (self._clock.ticks_add(0, -1) + 1) // 2
        if type(self._interval) is not int or not 0 < self._interval < half:
            raise ValueError("Intervalo de muestra fuera del rango de ticks_diff")
        if (type(self._calibration_samples) is not int or self._calibration_samples <= 0
                or type(self._calibration_interval) is not int or self._calibration_interval < 0
                or type(self._calibration_min_valid) is not int
                or not 1 <= self._calibration_min_valid <= 100):
            raise ValueError("Parámetros de calibración inválidos")
        if type(self._axis_map) not in (tuple, list) or len(self._axis_map) != 3:
            raise ValueError("axis_map requiere tres ejes con signo")
        if any(type(axis) is not int or abs(axis) not in (1, 2, 3) for axis in self._axis_map):
            raise ValueError("axis_map usa +/-1, +/-2, +/-3")
        if len(set(abs(axis) for axis in self._axis_map)) != 3:
            raise ValueError("No repetir ejes en axis_map")
        inversions = sum(abs(self._axis_map[i]) > abs(self._axis_map[j])
                         for i in range(3) for j in range(i + 1, 3))
        negative = sum(axis < 0 for axis in self._axis_map)
        if (inversions + negative) % 2:
            raise ValueError("axis_map debe conservar un sistema de ejes derecho")

    def init(self):
        if self._closed:
            raise RuntimeError("IMU cerrada; crear una nueva instancia")
        if self._initialized:
            return
        if self._clock is None:
            import time
            self._clock = time
        try:
            self._validate()
            if self._bus is None:
                if self._pin_factory is None or self._bus_factory is None:
                    from machine import Pin, SoftI2C
                    self._pin_factory = self._pin_factory or Pin
                    self._bus_factory = self._bus_factory or SoftI2C
                self._bus = self._bus_factory(
                    sda=self._pin_factory(self._sda_pin),
                    scl=self._pin_factory(self._scl_pin),
                    freq=self._frequency, timeout=self._timeout)
            self._driver = self._driver_factory(
                bus=self._bus, addr=self._address, attempts=self._attempts,
                sleep_ms=self._sleep, expected_who_am_i=self._expected_who_am_i)
            self._driver.set_accel_range(ACCEL_RANGES[self._accel_range][0])
            self._driver.set_gyro_range(GYRO_RANGES[self._gyro_range][0])
            self._initialized = True
            self.last_status = self.NEVER_READ
        except BaseException:
            try:
                self.deinit()
            except BaseException:
                pass
            raise

    def _ready(self):
        if not self._initialized:
            raise RuntimeError("Inicializar la IMU antes de leer")

    def _map(self, vector):
        values = []
        for axis in self._axis_map:
            value = vector[_AXES[abs(axis) - 1]]
            if not _finite(value):
                raise ValueError("Muestra IMU no finita")
            values.append(value if axis > 0 else -value)
        return values

    def _sample(self, apply_offsets=True):
        raw = self._driver.read_sample()
        accel = self._map(raw["accel"])
        gyro = self._map(raw["gyro"])
        temperature = raw.get("temperature")
        if temperature is not None and not _finite(temperature):
            raise ValueError("Temperatura no finita")
        ax, ay, az = accel
        if ax * ax + ay * ay + az * az == 0:
            raise ValueError("Vector de aceleración nulo: inclinación indefinida")
        if apply_offsets:
            gyro = [gyro[i] - self._offsets[i] for i in range(3)]
        roll = atan2(ay, az) * 180 / pi
        pitch = atan2(-ax, sqrt(ay * ay + az * az)) * 180 / pi
        return {"accel": dict(zip(_AXES, accel)), "gyro": dict(zip(_AXES, gyro)),
                "roll": roll, "pitch": pitch, "temperature": temperature}

    def read(self):
        """Medición inmediata; None ante fallo. update aplica el intervalo."""
        self._ready()
        self._last_attempt = self._clock.ticks_ms()
        result = None
        try:
            result = self._sample()
            self.last_status = self.OK
            self.last_error = None
        except (ValueError, KeyError, TypeError, OverflowError) as error:
            self.last_status = self.INVALID_DATA
            self.last_error = str(error)
        except OSError as error:
            self.last_status = self.READ_ERROR
            self.last_error = str(error)
        self.last_measurement_ms = self._clock.ticks_ms()
        self.measurement_count += 1
        if result is not None:
            self.last_sample = result
            self.last_valid_ms = self.last_measurement_ms
        return result

    def update(self):
        self._ready()
        now = self._clock.ticks_ms()
        if self._last_attempt is not None:
            elapsed = self._clock.ticks_diff(now, self._last_attempt)
            if 0 <= elapsed < self._interval:
                return None
        return self.read()

    def age_ms(self):
        if self.last_valid_ms is None:
            return None
        age = self._clock.ticks_diff(self._clock.ticks_ms(), self.last_valid_ms)
        return age if age >= 0 else None

    def calibrate_gyro(self, samples=None):
        """Bloqueante y explícita: inmovilizar y detener la aplicación primero.

        No detecta movimiento; no llamar mientras App deba atender actuadores.
        Offsets en ejes del casco, solo RAM. Un fallo no reemplaza offsets previos.
        """
        self._ready()
        samples = self._calibration_samples if samples is None else samples
        if type(samples) is not int or samples <= 0:
            raise ValueError("samples debe ser un entero positivo")
        log("INFO", "Calibración solicitada: mantener IMU inmóvil durante toda la captura")
        totals = [0.0, 0.0, 0.0]
        valid = 0
        for index in range(samples):
            try:
                sample = self._sample(apply_offsets=False)
                for i, axis in enumerate(_AXES):
                    totals[i] += sample["gyro"][axis]
                valid += 1
            except (OSError, ValueError, KeyError, TypeError, OverflowError):
                pass
            if index + 1 < samples:
                self._sleep(self._calibration_interval)
        self.calibration_valid_samples = valid
        if valid * 100 < samples * self._calibration_min_valid:
            raise ValueError("Calibración rechazada: demasiadas lecturas fallidas")
        self._offsets = tuple(total / valid for total in totals)
        # No exponer una muestra anterior corregida con los offsets antiguos.
        self.last_sample = None
        self.last_valid_ms = None
        self.last_measurement_ms = None
        self._last_attempt = None
        self.last_status = self.NEVER_READ
        self.last_error = None
        return self.gyro_offsets

    def deinit(self):
        self._initialized = False
        if self._closed:
            return
        error = None
        if self._driver is not None:
            try:
                self._driver.deinit()  # Bus externo para la biblioteca, no lo cierra.
                self._driver = None
            except BaseException as caught:
                error = caught
        if self._owns_bus and self._bus is not None:
            try:
                release = getattr(self._bus, "deinit", None)
                if release is not None:
                    release()
                self._bus = None
            except BaseException as caught:
                if error is None:
                    error = caught
        self._closed = error is None
        if error is not None:
            raise error

    def setup(self):
        self.init()

    def shutdown(self):
        self.deinit()
