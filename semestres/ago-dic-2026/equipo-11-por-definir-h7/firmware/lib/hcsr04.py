"""Librería HCSR04 original: Trigger/Echo, conversión y API conservadas.

Solo para sensores con ese protocolo, no para variantes UART impermeables.
Echo debe ser compatible con 3.3 V: adaptar externamente si entrega 5 V.
"""


class EchoTimeout(OSError):
    """No llegó un eco o no terminó dentro del timeout configurado."""


class HCSR04:
    def __init__(self, trigger_pin, echo_pin, echo_timeout_us=500*2*30,
                 pin_factory=None, pulse_us=None, sleep_us=None):
        if type(echo_timeout_us) is not int or not 0 < echo_timeout_us <= 30000:
            raise ValueError("Echo timeout debe estar entre 1 y 30000 us")
        if pin_factory is None or pulse_us is None:
            import machine
            if pin_factory is None:
                pin_factory = machine.Pin
            if pulse_us is None:
                pulse_us = machine.time_pulse_us
        if sleep_us is None:
            import time
            sleep_us = time.sleep_us
        self.trigger = None
        self.echo = None
        self.echo_timeout_us = echo_timeout_us
        self._pulse_us = pulse_us
        self._sleep_us = sleep_us
        try:
            self.trigger = pin_factory(trigger_pin, mode=pin_factory.OUT, value=0)
            self.echo = pin_factory(echo_pin, mode=pin_factory.IN)
        except BaseException:
            try:
                self.deinit()
            except BaseException:
                pass
            raise

    def _send_pulse_and_wait(self):
        self.trigger.value(0)
        self._sleep_us(5)
        try:
            self.trigger.value(1)
            self._sleep_us(10)
        finally:
            self.trigger.value(0)
        try:
            pulse_time = self._pulse_us(self.echo, 1, self.echo_timeout_us)
        except OSError as error:
            if error.args and error.args[0] == 110:  # ETIMEDOUT en ESP32.
                raise EchoTimeout("Timeout del Echo")
            raise
        if pulse_time in (-1, -2):
            raise EchoTimeout("Echo sin inicio/fin dentro del timeout")
        if pulse_time <= 0:
            raise ValueError("Duración de Echo inválida")
        return pulse_time

    def distance_cm(self):
        pulse_time = self._send_pulse_and_wait()
        # Fórmula original, equivalente a pulse_time / 58.2.
        return (pulse_time / 2) / 29.1

    def deinit(self):
        # Pin no ofrece deinit portable; conservar Trigger como salida LOW.
        # No desconecta la alimentación del sensor.
        if self.trigger is not None:
            self.trigger.value(0)
