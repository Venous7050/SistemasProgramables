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
# Archivo: firmware/core/command_supervisor.py

"""Plazos locales y cortes cooperativos, sin transporte ni esperas."""


class CommandSupervisor:
    def __init__(self, motors=None, pump=None, clock=None, emit=None, servo=None):
        if clock is None:
            import time
            clock = time
        self.clock = clock
        self.actuators = {"propulsion": motors, "pump": pump, "servo": servo}
        self.active = {}
        self.connected = False
        self.state = "INIT"
        self.emit = emit or (lambda *args: None)
        self.dirty = True
        self.faults = set()

    def setup(self):
        self.safe_stop("unsafe_state")
        self.state = "DISCONNECTED"

    def reserve(self, actuator, identifier, duration_ms):
        # Calcular el plazo ANTES de permitir que la HAL active una salida.
        now = self.clock.ticks_ms()
        half = (self.clock.ticks_add(0, -1) + 1) // 2
        if not 0 < duration_ms < half:
            raise ValueError("unsafe deadline")
        deadline = self.clock.ticks_add(now, duration_ms)
        self.active[actuator] = (identifier, deadline)

    def cancel(self, actuator):
        self.active.pop(actuator, None)

    def stop(self, actuator, result="completed", reason=None):
        target = self.actuators[actuator]
        try:
            if target is not None:
                if actuator == "servo":
                    target.release()
                else:
                    (target.stop if actuator == "propulsion" else target.off)()
        except Exception:
            self.faults.add(actuator)
            self.state = "SAFE_STOP"
            self.dirty = True
            # Mantener el plazo para volver a intentar el corte en update().
            raise
        previous = self.active.pop(actuator, None)
        self.dirty = True
        if previous is not None:
            self.emit(previous[0], actuator, result, reason)

    def safe_stop(self, reason="unsafe_state"):
        self.state = "SAFE_STOP"
        for actuator in ("propulsion", "pump", "servo"):
            try:
                self.stop(actuator, "failed", reason)
            except Exception:
                pass  # Intentar ambos cortes y reintentar en la siguiente vuelta.

    def set_connected(self, connected):
        if connected != self.connected:
            self.safe_stop("unsafe_state")
            self.connected = connected
            self.dirty = True
        self.state = ("READY" if connected and not self.faults else
                      "SAFE_STOP" if self.faults else "DISCONNECTED")

    def update(self):
        if not self.connected or self.faults:
            self.safe_stop("internal_error" if self.faults else "unsafe_state")
            if not self.faults:
                self.state = "DISCONNECTED"
            return
        try:
            now = self.clock.ticks_ms()
            for actuator in tuple(self.active):
                if self.clock.ticks_diff(now, self.active[actuator][1]) >= 0:
                    self.state = "SAFE_STOP"
                    self.stop(actuator)
            servo = self.actuators["servo"]
            executing = bool(self.active) or (servo is not None and servo.pwm_enabled)
            self.state = "EXECUTING" if executing else "READY"
        except Exception:
            self.safe_stop("internal_error")
            self.faults.add("clock_or_stop")

    def shutdown(self):
        self.connected = False
        self.safe_stop()
