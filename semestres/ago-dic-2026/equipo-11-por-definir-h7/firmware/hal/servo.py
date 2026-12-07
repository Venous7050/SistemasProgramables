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
# Archivo: firmware/hal/servo.py

"""SG90 mediante PWM a 50 Hz, sin realimentación ni barridos.

Alimentación del servo externa y adecuada; nunca desde un GPIO. Verificar
compatibilidad de señal de 3.3 V y referencia de tierra según el circuito.
Una posición inicial configurada puede mover inmediatamente el eje, cuya
posición física al arrancar es desconocida. Sin posición inicial, duty=0:
no se emiten pulsos de posición. Esto no garantiza inmovilidad física.
"""


class Servo:
    def __init__(self, pin, frequency_hz=50, min_pulse_us=1000,
                 max_pulse_us=2000, min_angle=0, max_angle=180,
                 center_angle=90, open_angle=None, closed_angle=None,
                 initial_angle=None, pin_factory=None, pwm_factory=None):
        self._pin_number = pin
        self._frequency = frequency_hz
        self._min_pulse = min_pulse_us
        self._max_pulse = max_pulse_us
        self._min_angle = min_angle
        self._max_angle = max_angle
        self._center = center_angle
        self._open = open_angle
        self._closed_angle = closed_angle
        self._initial = initial_angle
        self._pin_factory = pin_factory
        self._pwm_factory = pwm_factory
        self._pin = None
        self._pwm = None
        self._target_angle = None
        self._last_pulse_ns = None
        self._pwm_enabled = False
        self._initialized = False
        self._closed = False
        self._failed = False

    @property
    def target_angle(self):
        """Último objetivo enviado, no posición física medida."""
        return self._target_angle

    @property
    def is_initialized(self):
        return self._initialized

    @property
    def pwm_enabled(self):
        """Salida lógica de pulsos, sin inferir posición física."""
        return self._pwm_enabled

    def _number(self, value):
        return type(value) in (int, float) and -float("inf") < value < float("inf")

    def _validate_angle(self, angle):
        if not self._number(angle) or not self._min_angle <= angle <= self._max_angle:
            raise ValueError("Ángulo fuera del rango configurado")

    def _validate(self):
        if type(self._pin_number) is not int or self._pin_number < 0:
            raise ValueError("Configurar un GPIO de salida válido para el servo")
        if type(self._frequency) is not int or self._frequency != 50:
            raise ValueError("El SG90 requiere PWM configurado a 50 Hz")
        if (type(self._min_pulse) is not int or type(self._max_pulse) is not int
                or not 0 < self._min_pulse < self._max_pulse < 20000):
            raise ValueError("Pulsos deben cumplir 0 < mínimo < máximo < 20000 us")
        if (not self._number(self._min_angle) or not self._number(self._max_angle)
                or self._min_angle >= self._max_angle):
            raise ValueError("Rango de ángulos inválido")
        self._validate_angle(self._center)
        if (self._open is None) != (self._closed_angle is None):
            raise ValueError("Configurar apertura y cierre juntos, o ambos None")
        if self._open is not None:
            self._validate_angle(self._open)
            self._validate_angle(self._closed_angle)
            if self._open == self._closed_angle:
                raise ValueError("Apertura y cierre deben ser posiciones distintas")
        if self._initial is not None:
            self._validate_angle(self._initial)

    def init(self):
        if self._closed or self._failed:
            raise RuntimeError("Servo terminal; crear una nueva instancia")
        if self._initialized:
            return
        try:
            self._validate()
            if self._pin_factory is None or self._pwm_factory is None:
                from machine import Pin, PWM
                if self._pin_factory is None:
                    self._pin_factory = Pin
                if self._pwm_factory is None:
                    self._pwm_factory = PWM
            self._pin = self._pin_factory(
                self._pin_number, self._pin_factory.OUT, value=0)
            self._pwm = self._pwm_factory(self._pin, freq=50, duty_u16=0)
            self._initialized = True
            if self._initial is not None:
                self.set_angle(self._initial)
        except BaseException:
            self._fail()
            raise

    def _ready(self):
        if not self._initialized or self._closed or self._failed:
            raise RuntimeError("Inicializar el servo antes de enviar órdenes")

    def _fail(self):
        self._failed = True
        try:
            self.deinit()
        except BaseException:
            pass  # Intentado el cierre; preservar la excepción original.

    def set_angle(self, degrees):
        self._ready()
        self._validate_angle(degrees)
        pulse_ns = int((self._min_pulse +
                        (degrees - self._min_angle) *
                        (self._max_pulse - self._min_pulse) /
                        (self._max_angle - self._min_angle)) * 1000 + 0.5)
        try:
            if pulse_ns != self._last_pulse_ns:
                duty_ns = getattr(self._pwm, "duty_ns", None)
                if duty_ns is not None:
                    duty_ns(pulse_ns)
                else:
                    duty = (pulse_ns * 65535 + 10000000) // 20000000
                    self._pwm.duty_u16(duty)
                self._last_pulse_ns = pulse_ns
            self._target_angle = degrees
            self._pwm_enabled = True
        except BaseException:
            self._fail()
            raise

    def center(self):
        self.set_angle(self._center)

    def release(self):
        """Quitar pulsos sin cerrar la HAL ni ordenar una posición."""
        if self._pwm is not None:
            self._pwm.duty_u16(0)
        self._last_pulse_ns = None
        self._pwm_enabled = False

    def open(self):
        self._ready()
        if self._open is None:
            raise ValueError("Apertura y cierre pendientes de calibración")
        self.set_angle(self._open)

    def close(self):
        self._ready()
        if self._closed_angle is None:
            raise ValueError("Apertura y cierre pendientes de calibración")
        self.set_angle(self._closed_angle)

    def update(self):
        # El periférico PWM mantiene la señal; no reescribir ni estimar el eje.
        self._ready()

    def deinit(self):
        """Quitar pulsos y liberar PWM, sin ordenar otra posición.

        Mantener señal LOW no mantiene el eje: puede perder torque de retención.
        Un error de cierre permite reintentar. target_angle conserva la última
        orden exitosa como historial; is_initialized pasa a False.
        """
        if self._closed:
            return
        self._initialized = False
        error = None
        if self._pwm is not None:
            try:
                self._pwm.duty_u16(0)
                self._pwm_enabled = False
            except BaseException as caught:
                error = caught
            try:
                self._pwm.deinit()
                self._pwm = None
                self._pwm_enabled = False
            except BaseException as caught:
                if error is None:
                    error = caught
        if self._pin is not None:
            try:
                self._pin.init(self._pin_factory.OUT, value=0)
            except BaseException as caught:
                if error is None:
                    error = caught
        self._closed = error is None
        self._failed = self._failed or error is not None
        if error is not None:
            raise error

    def setup(self):
        self.init()

    def shutdown(self):
        self.deinit()
