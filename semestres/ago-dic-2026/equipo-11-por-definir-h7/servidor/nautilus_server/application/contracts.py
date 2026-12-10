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
# Archivo: servidor/nautilus_server/application/contracts.py

"""Validación pura del protocolo; sin Paho ni terminal."""
import json
import math

REASONS = {"invalid_payload", "out_of_range", "unknown_command", "unsafe_state",
           "unsupported_capability", "not_calibrated", "actuator_unavailable",
           "busy", "internal_error"}
RESULTS = {"accepted", "applied", "completed", "rejected", "failed", "duplicate"}


def finite(value):
    return type(value) in (int, float) and math.isfinite(value)


def identifier(value):
    return isinstance(value, str) and 0 < len(value) <= 128 and all(32 < ord(c) < 127 for c in value)


def require(condition, reason="invalid_payload"):
    if not condition:
        raise ValueError(reason)


def validate_command(actuator, data):
    require(type(data.get("schema")) is int and data["schema"] == 1)
    require(identifier(data.get("command_id")))
    if actuator == "propulsion":
        left, right = data.get("left_pct"), data.get("right_pct")
        require(finite(left) and finite(right))
        require(0 <= left <= 100 and 0 <= right <= 100, "out_of_range")
        if left or right or "duration_ms" in data:
            require(type(data.get("duration_ms")) is int)
            require(100 <= data["duration_ms"] <= 1000, "out_of_range")
    elif actuator == "pump":
        require(type(data.get("enabled")) is bool)
        if data["enabled"]:
            require(type(data.get("duration_ms")) is int)
            require(100 <= data["duration_ms"] <= 5000, "out_of_range")
        else:
            require("duration_ms" not in data)
    elif actuator == "servo":
        controls = set(data) & {"position", "angle_deg", "enabled"}
        require(len(controls) == 1)
        if "angle_deg" in controls:
            require(finite(data["angle_deg"]))
            require(0 <= data["angle_deg"] <= 180, "out_of_range")
        elif "enabled" in controls:
            require(data["enabled"] is False)
        else:
            require(data["position"] in ("open", "closed"))
    else:
        raise ValueError("unknown_command")


def decode(payload, max_bytes):
    raw = payload.encode("utf-8") if isinstance(payload, str) else payload
    require(isinstance(raw, bytes) and len(raw) <= max_bytes)
    def reject_constant(value):
        raise ValueError("non-finite JSON")
    data = json.loads(raw.decode("utf-8"), parse_constant=reject_constant)
    require(isinstance(data, dict))
    # json.loads('1e999') produce inf sin pasar por parse_constant.
    def tree(value):
        if isinstance(value, float):
            return math.isfinite(value)
        if isinstance(value, dict):
            return all(tree(v) for v in value.values())
        if isinstance(value, list):
            return all(tree(v) for v in value)
        return True
    require(tree(data))
    require(type(data.get("schema")) is int and data["schema"] == 1)
    return data


def validate_event(resource, data):
    if resource.startswith("telemetry/"):
        require(resource in ("telemetry/ultrasonic/front", "telemetry/ultrasonic/tank", "telemetry/imu", "telemetry/gps", "telemetry/optical/tank"), "unknown telemetry")
        require(type(data.get("seq")) is int and data["seq"] >= 0)
        require(type(data.get("ticks_ms")) is int and data["ticks_ms"] >= 0)
        require(type(data.get("valid")) is bool)
        keys = (("accel_m_s2", "gyro_deg_s") if resource == "telemetry/imu" else
                ("latitude_deg", "longitude_deg") if resource == "telemetry/gps" else
                ("distance_cm", "voltage_v", "fill_percent") if resource == "telemetry/optical/tank" else ("distance_cm",))
        if resource == "telemetry/gps":
            require(type(data.get("fix")) is bool and data["fix"] == data["valid"])
        if not data["valid"]:
            require(all(key in data and data[key] is None for key in keys))
            require(data.get("error") in ("timeout", "out_of_range", "read_error", "no_fix") if resource == "telemetry/gps" else
                    data.get("error") in ("timeout", "out_of_range", "read_error"))
        elif resource == "telemetry/imu":
            for key in keys:
                vector = data.get(key)
                require(isinstance(vector, dict) and set(vector) == {"x", "y", "z"})
                require(all(finite(value) for value in vector.values()))
        elif resource == "telemetry/gps":
            require(finite(data.get("latitude_deg")) and -90 <= data["latitude_deg"] <= 90)
            require(finite(data.get("longitude_deg")) and -180 <= data["longitude_deg"] <= 180)
        elif resource == "telemetry/optical/tank":
            require(finite(data.get("distance_cm")) and 4 <= data["distance_cm"] <= 30)
            require(finite(data.get("voltage_v")) and 0 < data["voltage_v"] <= 10.0)
            percent = data.get("fill_percent")
            require("fill_percent" in data and (percent is None or (finite(percent) and 0 <= percent <= 100)))
        else:
            require(finite(data.get("distance_cm")) and data["distance_cm"] > 0)
    elif resource == "ack":
        require(identifier(data.get("command_id")))
        require(identifier(data.get("actuator")))
        require(data.get("result") in RESULTS and "reason" in data)
        require(data["reason"] is None or data["reason"] in REASONS)
        if data["result"] in ("rejected", "failed"):
            require(data["reason"] in REASONS)
    elif resource == "status":
        require(type(data.get("online")) is bool)
    elif resource == "state/actuators":
        for name in ("propulsion", "pump", "servo"):
            require(isinstance(data.get(name), dict))
            require(type(data[name].get("available")) is bool)
            if not data[name]["available"]:
                require(data[name].get("reason") in REASONS)
        require(all(finite(data["propulsion"].get(key)) and 0 <= data["propulsion"][key] <= 100 for key in ("left_pct", "right_pct")))
        require(type(data["pump"].get("enabled")) is bool)
        servo = data["servo"]
        require(servo.get("position") == "unknown")
        if servo["available"]:
            require(servo.get("calibrated") is False)
            require(type(servo.get("pwm_enabled")) is bool)
            require("target_angle_deg" in servo)
            angle = servo["target_angle_deg"]
            require(angle is None or (finite(angle) and 0 <= angle <= 180))
    else:
        raise ValueError("unknown resource")
