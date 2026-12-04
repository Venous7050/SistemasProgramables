# MEOWGUARD — Sistemas Programables
# Integrantes: Mónica Moreno Torres (23241119) y Leonardo Gael Niño Cabrera (23240382)
# Archivo: control.py
# Objetivo: Validar órdenes y potencia, gestionar modo manual/automático y vencimiento de movimiento.

"""Shared command ownership, power and dead-man timeout for web and MQTT."""

COMMAND_TIMEOUT_MS = 650
DEFAULT_POWER = 55
REFERENCE_POWER = 60


def parse_power(value):
    if isinstance(value, bool):
        raise ValueError('Potencia invalida')
    if isinstance(value, str):
        if not value.isdigit():
            raise ValueError('Potencia debe ser un entero de 0 a 100')
        value = int(value)
    if not isinstance(value, int) or not 0 <= value <= 100:
        raise ValueError('Potencia debe estar entre 0 y 100')
    return value


class Control:
    def __init__(self, ticks_diff):
        self.diff = ticks_diff
        self.mode = 'manual'
        self.command = 's'
        self.source = 'web'
        self.power = DEFAULT_POWER
        self.last_command = 0

    def apply(self, command, now, source='web', power=None):
        if command not in (None, 'stop', 's', 'manual', 'auto', 'f', 'b', 'l', 'r'):
            raise ValueError('Comando desconocido')
        new_power = self.power if power is None else parse_power(power)
        reset = command == 'auto' and (self.mode != 'auto' or self.source != source or source == 'web')
        self.power = new_power
        if command is not None:
            self.source = source
            self.last_command = now
            self.mode = 'auto' if command == 'auto' else 'manual'
            self.command = command if command in ('f', 'b', 'l', 'r') else 's'
        if self.power == 0:
            self.mode = 'manual'
            self.command = 's'
            reset = False
        return reset

    def expired(self, now):
        needs_lease = self.mode == 'manual' and self.command != 's'
        return needs_lease and self.diff(now, self.last_command) > COMMAND_TIMEOUT_MS

    def scale(self, base):
        # Scale autonomous maneuver speeds relative to the cruise reference.
        return min(100, max(0, (base * self.power + REFERENCE_POWER // 2) // REFERENCE_POWER))

    def stop(self):
        self.mode = 'manual'
        self.command = 's'
