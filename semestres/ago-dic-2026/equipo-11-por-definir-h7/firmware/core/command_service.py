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
# Archivo: firmware/core/command_service.py

"""Validación, admisión, deduplicación y salidas lógicas v1."""
from core.mqtt.serializer import command_id, finite, finite_tree


class CommandService:
    def __init__(self, supervisor, available=None, independent_pwm=False,
                 pump_safe=None, motor_max_pct=100, cache_size=128, emit=None,
                 servo_bypass=False, servo_min_angle=0, servo_max_angle=180):
        if type(cache_size) is not int or cache_size <= 0:
            raise ValueError("cache_size")
        self.supervisor = supervisor
        self.available = available or (lambda actuator: False)
        self.independent_pwm = independent_pwm
        self.pump_safe = pump_safe or (lambda: False)
        self.motor_max_pct = motor_max_pct
        self.servo_bypass = servo_bypass
        self.servo_min_angle = servo_min_angle
        self.servo_max_angle = servo_max_angle
        self.cache_size = cache_size
        self.seen = []
        self.emit = emit or (lambda *args: None)
        supervisor.emit = self.emit

    def _validate(self, actuator, data):
        if not finite_tree(data):
            return "invalid_payload"
        if type(data.get("schema")) is not int or data["schema"] != 1:
            return "invalid_payload"
        if actuator == "servo":
            # El bypass acepta ángulos nominales, nunca inventa open/closed.
            if not self.servo_bypass or "position" in data:
                return "not_calibrated"
            if "angle_deg" in data:
                if "enabled" in data or not finite(data["angle_deg"]):
                    return "invalid_payload"
                if not (0 <= data["angle_deg"] <= 180 and
                        self.servo_min_angle <= data["angle_deg"] <= self.servo_max_angle):
                    return "out_of_range"
            elif data.get("enabled") is not False:
                return "invalid_payload"
            return None
        if actuator == "propulsion":
            left, right = data.get("left_pct"), data.get("right_pct")
            if not finite(left) or not finite(right):
                return "invalid_payload"
            if not (0 <= left <= 100 and 0 <= right <= 100):
                return "out_of_range"
            moving = left > 0 or right > 0
            if moving or "duration_ms" in data:
                duration = data.get("duration_ms")
                if type(duration) is not int:
                    return "invalid_payload"
                if not 100 <= duration <= 1000:
                    return "out_of_range"
            if max(left, right) > self.motor_max_pct:
                return "out_of_range"
            if left != right and not self.independent_pwm:
                return "unsupported_capability"
        elif actuator == "pump":
            if type(data.get("enabled")) is not bool:
                return "invalid_payload"
            if data["enabled"]:
                duration = data.get("duration_ms")
                if type(duration) is not int:
                    return "invalid_payload"
                if not 100 <= duration <= 5000:
                    return "out_of_range"
            elif "duration_ms" in data:
                return "invalid_payload"
        else:
            return "unknown_command"
        return None

    def handle(self, actuator, data):
        identifier = data.get("command_id") if isinstance(data, dict) else None
        if not command_id(identifier):
            return  # Sin ID confiable no inventar correlación.
        if identifier in self.seen or any(identifier == item[0] for item in self.supervisor.active.values()):
            self.emit(identifier, actuator, "duplicate", None)
            return
        self.seen.append(identifier)
        if len(self.seen) > self.cache_size:
            self.seen.pop(0)
        reason = self._validate(actuator, data)
        if reason is None and not self.available(actuator):
            reason = "actuator_unavailable"
        if reason is None and (not self.supervisor.connected or self.supervisor.faults):
            reason = "unsafe_state"
        if reason is None and actuator == "pump" and data["enabled"]:
            if actuator in self.supervisor.active or self.supervisor.actuators[actuator].is_on:
                reason = "busy"
            else:
                try:
                    if not self.pump_safe():
                        reason = "unsafe_state"
                except Exception:
                    reason = "unsafe_state"
        if reason:
            self.emit(identifier, actuator, "rejected", reason)
            return
        self.emit(identifier, actuator, "accepted", None)
        if not self.supervisor.connected or self.supervisor.faults:
            self.emit(identifier, actuator, "failed", "unsafe_state")
            return
        target = self.supervisor.actuators[actuator]
        try:
            if actuator == "servo":
                if "angle_deg" in data:
                    target.set_angle(data["angle_deg"])
                    self.emit(identifier, actuator, "applied", None)
                else:
                    self.supervisor.stop("servo")
                    self.emit(identifier, actuator, "completed", None)
                self.supervisor.dirty = True
                return
            moving = (data["left_pct"] > 0 or data["right_pct"] > 0) if actuator == "propulsion" else data["enabled"]
            if moving:
                self.supervisor.reserve(actuator, identifier, data["duration_ms"])
                if actuator == "propulsion":
                    target.set_throttle(data["left_pct"], data["right_pct"])
                else:
                    target.on()
                self.supervisor.state = "EXECUTING"
                self.emit(identifier, actuator, "applied", None)
            else:
                self.supervisor.stop(actuator)
                self.emit(identifier, actuator, "completed", None)
            self.supervisor.dirty = True
        except Exception:
            self.supervisor.faults.add(actuator)
            self.supervisor.safe_stop("internal_error")
            self.emit(identifier, actuator, "failed", "internal_error")

    def snapshot(self):
        motors = self.supervisor.actuators["propulsion"]
        pump = self.supervisor.actuators["pump"]
        values = motors.applied_throttle if motors is not None else (0, 0)
        result = {"schema": 1,
                  "propulsion": {"available": self.available("propulsion"),
                                 "left_pct": values[0], "right_pct": values[1]},
                  "pump": {"available": self.available("pump"),
                           "enabled": bool(pump is not None and pump.is_on)},
                  "servo": {"available": False, "position": "unknown",
                            "reason": "not_calibrated"}}
        for name in ("propulsion", "pump"):
            if not result[name]["available"]:
                result[name]["reason"] = "actuator_unavailable"
        if self.servo_bypass:
            servo = self.supervisor.actuators["servo"]
            available = self.available("servo")
            result["servo"] = {"available": available, "position": "unknown",
                               "calibrated": False,
                               "target_angle_deg": servo.target_angle if servo is not None else None,
                               "pwm_enabled": bool(servo is not None and servo.pwm_enabled)}
            if not available:
                result["servo"]["reason"] = "actuator_unavailable"
        return result
