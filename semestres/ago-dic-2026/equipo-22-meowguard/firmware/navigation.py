# MEOWGUARD — Sistemas Programables
# Integrantes: Mónica Moreno Torres (23241119) y Leonardo Gael Niño Cabrera (23240382)
# Archivo: navigation.py
# Objetivo: Filtrar la lectura frontal y decidir las maniobras de evasión y recuperación.

"""Navigation and filtering, independent of ESP32 hardware."""

FRONT_STOP_CM = 20
FRONT_CLEAR_CM = 50
FRONT_SLOW_CM = 75
CRUISE_SPEED = 60
SLOW_SPEED = 45
REVERSE_SPEED = 50
TURN_SPEED = 75
# Use the same turn power at startup; avoid the former 95% boost.
TURN_START_SPEED = 75
TURN_START_MS = 100
REVERSE_MAX_MS = 3000
TURN_MS = 350
SETTLE_MS = 180
MAX_TURN_STEPS = 16
RECOVERY_REVERSE_MS = 650
RECOVERY_FORWARD_MS = 600
RECOVERY_FORWARD_SPEED = 45
RECOVERY_STOP_CM = 10
# Brief clearance after a turn does not mean the obstacle has been passed.
CLEAR_FORWARD_MS = 1500


def decode_front_pulse(pulse):
    """Keep timeouts distinct from malformed readings and real distances."""
    if pulse in (-1, -2):
        return None, 'no_echo'
    cm = pulse / 58.0
    if cm > 400:
        return None, 'out_of_range'
    if cm < 2:
        return None, 'invalid'
    return round(cm, 1), 'measured'


class FrontFilter:
    def __init__(self):
        self.samples = []
        self.good = 0
        self.no_echo_count = 0
        self.assumed_clear = False
        self.last_value = None

    def update(self, value, no_echo=False):
        if no_echo:
            self.no_echo_count += 1
            self.good += 1
            self.assumed_clear = self.no_echo_count >= 3
            if self.assumed_clear:
                self.samples = []
                self.last_value = None
            # Keep a recent close distance until three no-echo samples confirm
            # the requested assumption. Never publish a made-up cm distance.
            return self.last_value
        self.no_echo_count = 0
        self.assumed_clear = False
        if value is None or not 2 <= value <= 400:
            self.samples = []
            self.good = 0
            self.last_value = None
            return None
        self.good += 1
        self.samples.append(value)
        self.samples = self.samples[-3:]
        # A new close reading acts immediately; clearance needs confirmation.
        self.last_value = min(value, sorted(self.samples)[len(self.samples) // 2])
        return self.last_value


class Navigator:
    def __init__(self, ticks_diff):
        self.diff = ticks_diff
        self.reset()

    def reset(self):
        self.state = 'evaluate'
        self.since = None
        self.steps = 0
        self.direction = 'r'
        self.previous_turn = 'l'
        self.reason = 'Esperando ultrasonico'
        self.fault = None
        self.escape_turn = False
        self.clear_forward_since = None
        self.pending_state = None
        self.recovery_stage = 0
        self.reverse_used = False

    def enter(self, state, now, reason):
        if state not in ('forward', 'caution'):
            self.clear_forward_since = None
        self.state = state
        self.since = now
        self.reason = reason

    def stop_fault(self, reason, now):
        self.fault = reason
        self.enter('blocked', now, reason)
        return ('s', 0, 0)

    def choose_turn(self):
        # One fixed frontal sensor cannot compare the space on either side.
        return 'r' if self.previous_turn == 'l' else 'l'

    def begin_turn(self, now):
        # Keep the same direction within one escape maneuver to avoid oscillation.
        direction = self.direction if self.steps or self.escape_turn else self.choose_turn()
        if self.steps >= MAX_TURN_STEPS:
            return self.begin_recovery(now)
        self.steps += 1
        self.direction = direction
        self.previous_turn = direction
        side = 'derecha' if direction == 'r' else 'izquierda'
        self.enter('turn', now, 'Giro a ' + side + '; intento ' + str(self.steps) + '/' + str(MAX_TURN_STEPS))
        return ('s', 0, 0)

    def begin_reverse(self, now):
        if not self.escape_turn:
            self.steps = 0
            self.direction = self.choose_turn()
            self.escape_turn = True
            self.reverse_used = False
        if self.reverse_used:
            self.enter('before_turn', now, 'Obstaculo repetido: reversa inicial ya usada; mantener giro elegido')
            return ('s', 0, 0)
        self.reverse_used = True
        # A quick re-detection belongs to the same escape attempt: keep both
        # the chosen side and the total turn budget instead of alternating.
        side = 'derecha' if self.direction == 'r' else 'izquierda'
        self.enter('reverse', now, 'Obstaculo frontal; retroceder hasta 50 cm y mantener giro a ' + side)
        return ('s', 0, 0)

    def begin_recovery(self, now):
        self.escape_turn = True
        self.reverse_used = True
        if self.recovery_stage == 0:
            self.recovery_stage = 1
            self.steps = 0
            self.direction = 'l' if self.direction == 'r' else 'r'
            side = 'derecha' if self.direction == 'r' else 'izquierda'
            self.enter('recover_reverse', now, 'Limite de giros: reversa corta y cambiar giro a ' + side)
        elif self.recovery_stage == 1:
            self.recovery_stage = 2
            self.steps = 0
            self.enter('before_recovery_forward', now, 'Segundo limite: detener antes de avanzar con umbral de 10 cm')
        else:
            return self.stop_fault('Recuperacion agotada tras reversa, cambio de giro y avance corto', now)
        return ('s', 0, 0)

    def finish_recovery_forward(self, now, reason):
        self.enter('before_turn', now, reason + '; detener y volver a girar')
        return ('s', 0, 0)

    def active_stop_cm(self):
        if self.state in ('before_recovery_forward', 'recover_forward'):
            return RECOVERY_STOP_CM
        return FRONT_STOP_CM

    def confirm_clear_forward(self, now, front, assumed_clear):
        if not self.escape_turn:
            return
        if assumed_clear or front < FRONT_CLEAR_CM:
            self.clear_forward_since = None
        elif self.clear_forward_since is None:
            self.clear_forward_since = now
        elif self.diff(now, self.clear_forward_since) >= CLEAR_FORWARD_MS:
            self.escape_turn = False
            self.clear_forward_since = None
            self.steps = 0
            self.recovery_stage = 0
            self.reverse_used = False

    def step(self, now, front, valid, assumed_clear=False):
        stop = ('s', 0, 0)
        if self.fault:
            return stop
        if self.state == 'reverse_wait':
            # A time budget ending is not a permanent sensor/motor fault.
            # Stay stopped, preserve the chosen turn, and never restart reverse.
            if not valid or (front is None and not assumed_clear):
                self.reason = 'Reversa agotada; detenido esperando lectura frontal utilizable'
                return stop
            if assumed_clear or front >= FRONT_CLEAR_CM:
                self.enter('before_turn', now, 'Frente libre recuperado; preparar giro sin otra reversa')
                return stop
            self.reason = 'Reversa agotada; detenido esperando al menos 50 cm libres'
            return stop
        if not valid or (front is None and not assumed_clear):
            # Never restart an interrupted reverse with a fresh time budget.
            if self.state in ('reverse', 'recover_reverse', 'recover_forward'):
                reason = 'Lectura frontal perdida durante avance de recuperacion' if self.state == 'recover_forward' else 'Lectura frontal perdida en reversa'
                return self.stop_fault(reason, now)
            if self.state in ('before_turn', 'turn', 'after_turn', 'before_recovery_forward'):
                self.pending_state = self.state
            self.enter('sensor_wait', now, 'Esperando lectura frontal valida; maniobra pendiente')
            return stop
        if self.pending_state:
            state = self.pending_state
            self.pending_state = None
            self.enter(state, now, 'Retomar maniobra tras recuperar lectura frontal')
            return stop
        if self.state == 'recover_reverse':
            if assumed_clear or front >= FRONT_CLEAR_CM:
                self.enter('before_turn', now, 'Frente libre: finalizar reversa de recuperacion y preparar giro contrario')
                return stop
            if self.diff(now, self.since) >= RECOVERY_REVERSE_MS:
                self.enter('before_turn', now, 'Reversa corta terminada; detener antes del giro contrario')
                return stop
            return ('b', REVERSE_SPEED, REVERSE_SPEED)
        if self.state == 'before_recovery_forward':
            if self.diff(now, self.since) < SETTLE_MS:
                return stop
            if assumed_clear:
                return self.finish_recovery_forward(now, 'Sin distancia medida para aproximarse a 10 cm')
            if front <= RECOVERY_STOP_CM:
                return self.finish_recovery_forward(now, 'Obstaculo a 10 cm o menos')
            self.enter('recover_forward', now, 'Avance corto de recuperacion; umbral temporal de 10 cm')
            return ('f', RECOVERY_FORWARD_SPEED, RECOVERY_FORWARD_SPEED)
        if self.state == 'recover_forward':
            if assumed_clear:
                return self.finish_recovery_forward(now, 'Sin distancia medida durante la aproximacion')
            if front <= RECOVERY_STOP_CM:
                return self.finish_recovery_forward(now, 'Se alcanzo el umbral de 10 cm')
            if self.diff(now, self.since) >= RECOVERY_FORWARD_MS:
                return self.finish_recovery_forward(now, 'Tiempo de avance corto terminado')
            return ('f', RECOVERY_FORWARD_SPEED, RECOVERY_FORWARD_SPEED)
        if self.state == 'reverse':
            if assumed_clear or front >= FRONT_CLEAR_CM:
                reason = 'Sin eco confirmado; detener antes del giro' if assumed_clear else '50 cm libres; detener antes del giro'
                self.enter('before_turn', now, reason)
                return stop
            if self.diff(now, self.since) >= REVERSE_MAX_MS:
                self.enter('reverse_wait', now, 'Reversa agotada; detenido esperando al menos 50 cm libres')
                return stop
            return ('b', REVERSE_SPEED, REVERSE_SPEED)
        if self.state == 'before_turn':
            if self.diff(now, self.since) < SETTLE_MS:
                return stop
            return self.begin_turn(now)
        if self.state == 'turn':
            if self.diff(now, self.since) >= TURN_MS:
                self.enter('after_turn', now, 'Detener y volver a medir')
                return stop
            speed = TURN_START_SPEED if self.diff(now, self.since) < TURN_START_MS else TURN_SPEED
            return (self.direction, speed, speed)
        if self.state == 'after_turn':
            if self.diff(now, self.since) < SETTLE_MS:
                return stop
            if not assumed_clear and front < FRONT_CLEAR_CM:
                return self.begin_turn(now)
            self.enter('evaluate', now, 'Giro terminado')
        if not assumed_clear and front <= FRONT_STOP_CM:
            return self.begin_reverse(now)
        self.confirm_clear_forward(now, front, assumed_clear)
        speed = SLOW_SPEED if assumed_clear or front < FRONT_SLOW_CM else CRUISE_SPEED
        reason = 'Sin eco: espacio libre supuesto; avance lento' if assumed_clear else 'Avance'
        self.enter('caution' if speed == SLOW_SPEED else 'forward', now, reason)
        return ('f', speed, speed)
