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
# Archivo: firmware/hal/ultrasonic.py

"""Sensores Trigger/Echo y alternancia cooperativa, con lectura bloqueante acotada."""

from lib.hcsr04 import HCSR04, EchoTimeout
from core.tank_level import calculate_fill_percent

# Política para la DevKitC V4 clásica del proyecto. Se excluyen flash, UART0 y
# strapping; confirmar las reservas del módulo/circuito concreto (16/17, etc.).
_OUTPUT_PINS = (4, 13, 14, 16, 17, 18, 19, 21, 22, 23, 25, 26, 27, 32, 33)
_INPUT_PINS = _OUTPUT_PINS + (34, 35, 36, 39)


def _finite(value):
    return type(value) in (int, float) and -float("inf") < value < float("inf")


class UltrasonicSensor:
    NOT_READY = "NOT_READY"
    NEVER_READ = "NEVER_READ"
    OK = "OK"
    OUT_OF_RANGE = "OUT_OF_RANGE"
    TIMEOUT = "TIMEOUT"
    READ_ERROR = "READ_ERROR"

    def __init__(self, trigger_pin, echo_pin, echo_timeout_us=30000,
                 interval_ms=100, min_distance_cm=None, max_distance_cm=None,
                 driver_factory=None, clock=None):
        self.trigger_pin = trigger_pin
        self.echo_pin = echo_pin
        self._timeout = echo_timeout_us
        self._interval = interval_ms
        self._minimum = min_distance_cm
        self._maximum = max_distance_cm
        self._factory = driver_factory or HCSR04
        self._clock = clock
        self._driver = None
        self._coordinator = None
        self._initialized = False
        self._closed = False
        self._last_attempt = None
        self.last_distance_cm = None
        self.last_valid_ms = None
        self.last_measurement_ms = None
        self.last_status = self.NOT_READY
        self.last_error = None
        self.measurement_count = 0

    @property
    def is_initialized(self):
        return self._initialized

    def _validate(self):
        if (type(self.trigger_pin) is not int or self.trigger_pin not in _OUTPUT_PINS
                or type(self.echo_pin) is not int or self.echo_pin not in _INPUT_PINS
                or self.trigger_pin == self.echo_pin):
            raise ValueError("GPIO Trigger/Echo inválidos para DevKitC V4")
        if type(self._timeout) is not int or not 0 < self._timeout <= 30000:
            raise ValueError("Echo timeout debe estar entre 1 y 30000 us")
        half = (self._clock.ticks_add(0, -1) + 1) // 2
        if type(self._interval) is not int or not 0 < self._interval < half:
            raise ValueError("Intervalo fuera del rango seguro de ticks_diff")
        for bound in (self._minimum, self._maximum):
            if bound is not None and (not _finite(bound) or bound < 0):
                raise ValueError("Límite de distancia inválido")
        if self._maximum is not None:
            if self._maximum <= (self._minimum if self._minimum is not None else 0):
                raise ValueError("Distancia máxima debe superar la mínima")

    def init(self):
        if self._closed:
            raise RuntimeError("Sensor cerrado; crear una nueva instancia")
        if self._initialized:
            return
        if self._clock is None:
            import time
            self._clock = time
        self._validate()
        self._driver = self._factory(self.trigger_pin, self.echo_pin,
                                     echo_timeout_us=self._timeout)
        self._initialized = True
        self.last_status = self.NEVER_READ

    def _due(self, now):
        if self._last_attempt is None:
            return True
        elapsed = self._clock.ticks_diff(now, self._last_attempt)
        return elapsed < 0 or elapsed >= self._interval

    def age_ms(self):
        if self.last_valid_ms is None:
            return None
        age = self._clock.ticks_diff(self._clock.ticks_ms(), self.last_valid_ms)
        return age if age >= 0 else None

    def read_distance_cm(self):
        """None al fallar o si aún no toca medir; contador/estado distinguen casos.

        Consultar measurement_count para saber si hubo un nuevo intento. Tanto
        lectura directa como update respetan intervalo y coordinación compartida.
        """
        if not self._initialized:
            raise RuntimeError("Inicializar el sensor antes de medir")
        now = self._clock.ticks_ms()
        if not self._due(now):
            return None
        if self._coordinator is not None and not self._coordinator._claim(self, now):
            return None
        self._last_attempt = now
        result = None
        self.last_error = None
        try:
            raw = self._driver.distance_cm()
            if not _finite(raw) or raw <= 0:
                self.last_status = self.READ_ERROR
                self.last_error = "Distancia no positiva o no finita"
            elif ((self._minimum is not None and raw < self._minimum) or
                  (self._maximum is not None and raw > self._maximum)):
                self.last_status = self.OUT_OF_RANGE
                self.last_error = "Distancia fuera del rango configurado"
            else:
                result = raw
                self.last_status = self.OK
        except EchoTimeout as error:
            self.last_status = self.TIMEOUT
            self.last_error = str(error)
        except OSError as error:
            self.last_status = (self.TIMEOUT if error.args and error.args[0] == 110
                                else self.READ_ERROR)
            self.last_error = str(error)
        except Exception as error:
            self.last_status = self.READ_ERROR
            self.last_error = str(error)
        finally:
            self.last_measurement_ms = self._clock.ticks_ms()
            self.measurement_count += 1
            if self._coordinator is not None:
                self._coordinator._finish(self.last_measurement_ms)
        if result is not None:
            self.last_distance_cm = result
            self.last_valid_ms = self.last_measurement_ms
        return result

    def update(self):
        return self.read_distance_cm()

    def deinit(self):
        self._initialized = False
        if self._closed:
            return
        if self._driver is not None:
            self._driver.deinit()
        self._closed = True
        # Conservar la última lectura/estado como historial, no como lectura fresca.

    def setup(self):
        self.init()

    def shutdown(self):
        self.deinit()


class UltrasonicCoordinator:
    """Un intento por update como máximo; round-robin con espacio acústico.

    Registrar solo este componente en App, no además cada sensor. Al terminar
    un intento (también timeout) comienza la separación mínima. No duerme.
    """

    def __init__(self, front_sensor=None, tank_sensor=None,
                 min_trigger_interval_ms=60, clock=None,
                 empty_distance_cm=None, full_distance_cm=None):
        self._empty_distance = empty_distance_cm
        self._full_distance = full_distance_cm
        self.front_sensor = front_sensor
        self.tank_sensor = tank_sensor
        self._sensors = tuple(sensor for sensor in (front_sensor, tank_sensor)
                              if sensor is not None)
        self._gap = min_trigger_interval_ms
        self._clock = clock
        self._next = 0
        self._last_end = None
        self._busy = False
        self._started = []
        self._initialized = False
        self._closed = False
        if len(self._sensors) == 2 and front_sensor is tank_sensor:
            raise ValueError("Se requieren instancias independientes")
        for sensor in self._sensors:
            if sensor._coordinator is not None:
                raise ValueError("Sensor ya coordinado")
            sensor._coordinator = self

    def init(self):
        if self._closed:
            raise RuntimeError("Coordinador cerrado")
        if self._initialized:
            return
        if self._clock is None:
            import time
            self._clock = time
        half = (self._clock.ticks_add(0, -1) + 1) // 2
        if type(self._gap) is not int or not 0 < self._gap < half:
            raise ValueError("Separación acústica inválida")
        calculate_fill_percent(None, self._empty_distance, self._full_distance)
        used = []
        for sensor in self._sensors:
            for pin in (sensor.trigger_pin, sensor.echo_pin):
                if pin in used:
                    raise ValueError("Los sensores no pueden compartir GPIO")
                used.append(pin)
        try:
            for sensor in self._sensors:
                self._started.append(sensor)
                if sensor._clock is None:
                    sensor._clock = self._clock
                sensor.init()
            self._initialized = True
        except BaseException:
            try:
                self.deinit()
            except BaseException:
                pass
            raise

    def _claim(self, sensor, now):
        if not self._initialized or self._busy or self._sensors[self._next] is not sensor:
            return False
        if self._last_end is not None:
            elapsed = self._clock.ticks_diff(now, self._last_end)
            if elapsed >= 0 and elapsed < self._gap:
                return False
        self._busy = True
        return True

    def _finish(self, end):
        self._last_end = end
        self._next = (self._next + 1) % len(self._sensors)
        self._busy = False

    def update(self):
        if not self._initialized:
            raise RuntimeError("Inicializar el coordinador antes de actualizar")
        if self._sensors:
            self._sensors[self._next].update()

    def snapshot(self):
        """Consulta bajo demanda; una lectura inválida no produce nivel fresco."""
        result = {}
        for name, sensor in (("front", self.front_sensor), ("tank", self.tank_sensor)):
            result[name] = None if sensor is None else {
                "distance_cm": sensor.last_distance_cm,
                "age_ms": sensor.age_ms(),
                "last_valid_ms": sensor.last_valid_ms,
                "last_measurement_ms": sensor.last_measurement_ms,
                "status": sensor.last_status,
                "error": sensor.last_error,
                "initialized": sensor.is_initialized,
            }
        tank = self.tank_sensor
        result["fill_percent"] = calculate_fill_percent(
            tank.last_distance_cm if tank is not None and tank.is_initialized
            and tank.last_status == tank.OK else None,
            self._empty_distance, self._full_distance)
        return result

    def deinit(self):
        self._initialized = False
        if self._closed:
            return
        error = None
        pending = []
        for sensor in reversed(self._started):
            try:
                sensor.deinit()
            except BaseException as caught:
                pending.append(sensor)
                if error is None:
                    error = caught
        self._started = list(reversed(pending))
        self._closed = error is None
        if error is not None:
            raise error

    def setup(self):
        self.init()

    def shutdown(self):
        self.deinit()
