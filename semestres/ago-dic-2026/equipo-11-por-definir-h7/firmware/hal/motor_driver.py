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
# Archivo: firmware/hal/motor_driver.py

"""Dos motores con cuatro entradas PWM activas en HIGH (interfaz provisional).

Requiere verificar que LOW/LOW sea paro sin frenado activo en el puente real.
No maneja EN/STBY independientes. Alimentación de motores externa, nunca desde
GPIO; verificar lógica de 3.3 V y circuito antes de conectar. No controla los
niveles anteriores al inicio de MicroPython ni protege ante firmware bloqueado.
"""


class MotorDriver:
    def __init__(self, left_forward_pin, left_reverse_pin,
                 right_forward_pin, right_reverse_pin, frequency_hz=1000,
                 default_speed=30, max_speed=100, left_inverted=False,
                 right_inverted=False, reverse_deadtime_ms=100,
                 command_timeout_ms=2000, pin_factory=None, pwm_factory=None,
                 clock=None):
        self._numbers = (left_forward_pin, left_reverse_pin,
                         right_forward_pin, right_reverse_pin)
        self._frequency = frequency_hz
        self._speed = default_speed
        self._throttles = [default_speed, default_speed]
        self._max_speed = max_speed
        self._inverted = (left_inverted, right_inverted)
        self._deadtime = reverse_deadtime_ms
        self._timeout = command_timeout_ms
        self._pin_factory = pin_factory
        self._pwm_factory = pwm_factory
        self._clock = clock
        self._pins = []
        self._pwms = []
        self._duties = [0, 0, 0, 0]
        self._requested = (0, 0)  # Lógico: -1 atrás, 0 parado, +1 adelante.
        self._applied = [0, 0]  # Señales físicas, después de invertir montaje.
        self._last_direction = [0, 0]
        self._off_since = [None, None]
        self._last_command = None
        self._initialized = False
        self._closed = False
        self._failed = False

    @property
    def speed(self):
        return self._speed

    @property
    def requested_directions(self):
        return self._requested

    @property
    def applied_directions(self):
        """Orden física aplicada, no medición del movimiento real."""
        return (self._applied[0], self._applied[1])

    @property
    def applied_throttle(self):
        """PWM lógico aplicado por motor; cero después de stop()."""
        return tuple(max(self._duties[i * 2:i * 2 + 2]) * 100 / 65535
                     for i in range(2))

    @property
    def is_initialized(self):
        return self._initialized and not self._closed and not self._failed

    def _validate_speed(self, percent):
        if type(percent) not in (int, float) or not 0 <= percent <= self._max_speed:
            raise ValueError("Velocidad fuera del rango 0..max_speed")

    def _validate(self):
        for number in self._numbers:
            if type(number) is not int or number < 0:
                raise ValueError("Configurar cuatro GPIO de salida válidos")
        if len(set(self._numbers)) != 4:
            raise ValueError("Los cuatro GPIO de motores deben ser distintos")
        if type(self._frequency) is not int or self._frequency <= 0:
            raise ValueError("Frecuencia PWM debe ser un entero positivo")
        if type(self._max_speed) is not int or not 0 < self._max_speed <= 100:
            raise ValueError("max_speed debe estar entre 1 y 100")
        self._validate_speed(self._speed)
        if any(type(value) is not bool for value in self._inverted):
            raise ValueError("La inversión debe ser booleana")
        if type(self._deadtime) is not int or self._deadtime < 0:
            raise ValueError("deadtime debe ser un entero no negativo")
        if type(self._timeout) is not int or self._timeout <= 0:
            raise ValueError("timeout debe ser un entero positivo")
        half = (self._clock.ticks_add(0, -1) + 1) // 2
        if self._deadtime >= half or self._timeout >= half:
            raise ValueError("Intervalos fuera del rango seguro de ticks_diff")

    def init(self):
        if self._closed or self._failed:
            raise RuntimeError("Controlador terminal; crear una nueva instancia")
        if self._initialized:
            return
        try:
            if self._clock is None:
                import time
                self._clock = time
            self._validate()
            if self._pin_factory is None or self._pwm_factory is None:
                from machine import Pin, PWM
                if self._pin_factory is None:
                    self._pin_factory = Pin
                if self._pwm_factory is None:
                    self._pwm_factory = PWM
            # Poner las cuatro señales a LOW antes de construir cualquier PWM.
            for number in self._numbers:
                self._pins.append(self._pin_factory(
                    number, self._pin_factory.OUT, value=0))
            for pin in self._pins:
                self._pwms.append(self._pwm_factory(
                    pin, freq=self._frequency, duty_u16=0))
            self._initialized = True
        except BaseException:
            self._failed = True
            try:
                self.deinit()
            except BaseException:
                pass  # Preservar el error original tras intentar todo el cierre.
            raise

    def _ready(self):
        if not self._initialized or self._closed or self._failed:
            raise RuntimeError("Controlador no disponible")

    def _write(self, index, duty):
        if self._duties[index] != duty:
            self._pwms[index].duty_u16(duty)
            self._duties[index] = duty

    def _halt(self):
        """Intentar todas las salidas aunque una falle; no consultar el reloj."""
        self._requested = (0, 0)
        self._last_command = None
        error = None
        for index, pwm in enumerate(self._pwms):
            if pwm is None:
                continue
            try:
                pwm.duty_u16(0)
                self._duties[index] = 0
            except BaseException as caught:
                if error is None:
                    error = caught
        for motor in range(2):
            if self._duties[motor * 2:motor * 2 + 2] == [0, 0]:
                self._applied[motor] = 0
        if error is not None:
            raise error

    def _fatal(self):
        self._failed = True
        try:
            self._halt()
        except BaseException:
            pass  # La excepción de la operación original se propaga al llamador.

    def _stop_active(self, motor):
        self._write(motor * 2, 0)
        self._write(motor * 2 + 1, 0)
        self._applied[motor] = 0
        # Medir después de poner ambas señales a cero.
        self._off_since[motor] = self._clock.ticks_ms()

    def _reconcile(self, now):
        duties = [int(value * 65535 / 100 + 0.5) for value in self._throttles]
        targets = [self._requested[i] * (-1 if self._inverted[i] else 1)
                   if duties[i] else 0 for i in range(2)]
        for motor in range(2):
            if self._applied[motor] and self._applied[motor] != targets[motor]:
                self._stop_active(motor)
        for motor in range(2):
            direction = targets[motor]
            if not direction:
                continue
            if self._applied[motor] == 0 and self._last_direction[motor] == -direction:
                elapsed = self._clock.ticks_diff(now, self._off_since[motor])
                if elapsed < 0 or elapsed < self._deadtime:
                    continue
            index = motor * 2 + (0 if direction == 1 else 1)
            self._write(index, duties[motor])
            self._applied[motor] = direction
            self._last_direction[motor] = direction

    def _expired(self, now):
        if self._last_command is None:
            return False
        age = self._clock.ticks_diff(now, self._last_command)
        return age < 0 or age >= self._timeout

    def _command(self, left, right, speed):
        self._ready()
        if speed is not None:
            self._validate_speed(speed)
        try:
            now = self._clock.ticks_ms()
            if self._expired(now):
                self.stop()
            if speed is not None:
                self._speed = speed
            self._throttles = [self._speed, self._speed]
            if self._speed == 0:
                self.stop()
                return
            self._requested = (left, right)
            self._last_command = now
            self._reconcile(now)
        except BaseException:
            self._fatal()
            raise

    def forward(self, speed=None):
        self._command(1, 1, speed)

    def set_throttle(self, left_pct, right_pct):
        """Avance independiente; validar ambos antes de escribir cualquier PWM."""
        self._ready()
        self._validate_speed(left_pct)
        self._validate_speed(right_pct)
        try:
            now = self._clock.ticks_ms()
            if self._expired(now):
                self.stop()
            if left_pct == 0 and right_pct == 0:
                self.stop()
                return
            self._throttles = [left_pct, right_pct]
            self._requested = (1 if left_pct else 0, 1 if right_pct else 0)
            self._last_command = now
            self._reconcile(now)
        except BaseException:
            self._fatal()
            raise

    def reverse(self, speed=None):
        self._command(-1, -1, speed)

    def turn_left(self, speed=None):
        self._command(0, 1, speed)

    def turn_right(self, speed=None):
        self._command(1, 0, speed)

    def rotate_left(self, speed=None):
        self._command(-1, 1, speed)

    def rotate_right(self, speed=None):
        self._command(1, -1, speed)

    def left_forward(self, speed=None):
        self._command(1, 0, speed)

    def left_reverse(self, speed=None):
        self._command(-1, 0, speed)

    def right_forward(self, speed=None):
        self._command(0, 1, speed)

    def right_reverse(self, speed=None):
        self._command(0, -1, speed)

    def set_speed(self, percent):
        self._ready()
        self._validate_speed(percent)
        try:
            self._speed = percent
            self._throttles = [percent, percent]
            now = self._clock.ticks_ms()
            if percent == 0 or self._expired(now):
                self.stop()
            else:
                self._reconcile(now)
            # Solo los métodos de movimiento renuevan el timeout.
        except BaseException:
            self._fatal()
            raise

    def stop(self):
        # También utilizable antes de init, tras un error y durante el cierre.
        active = tuple(self._applied)
        try:
            self._halt()
            if any(active):
                now = self._clock.ticks_ms()
                for motor in range(2):
                    if active[motor]:
                        self._off_since[motor] = now
        except BaseException:
            self._failed = True
            raise

    def update(self):
        self._ready()
        try:
            now = self._clock.ticks_ms()
            if self._expired(now):
                self.stop()
            else:
                self._reconcile(now)
        except BaseException:
            self._fatal()
            raise

    def deinit(self):
        if self._closed:
            return
        self._initialized = False
        error = None
        try:
            self._halt()
        except BaseException as caught:
            error = caught
        for index, pwm in enumerate(self._pwms):
            if pwm is not None:
                try:
                    pwm.deinit()
                    self._pwms[index] = None
                except BaseException as caught:
                    if error is None:
                        error = caught
        # Después de desconectar PWM, conservar los GPIO como salidas LOW.
        for pin in self._pins:
            try:
                pin.init(self._pin_factory.OUT, value=0)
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
