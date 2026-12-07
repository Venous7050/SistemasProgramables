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
# Archivo: firmware/core/mqtt/serializer.py

"""JSON v1 y conversión única de las unidades HAL."""
import json


def finite(value):
    return type(value) in (int, float) and -float("inf") < value < float("inf")


def finite_tree(value):
    if type(value) is float:
        return finite(value)
    if isinstance(value, dict):
        return all(finite_tree(item) for item in value.values())
    if isinstance(value, list):
        return all(finite_tree(item) for item in value)
    return True


def decode(payload, max_bytes=1024):
    if not isinstance(payload, (bytes, str)):
        raise ValueError("invalid_payload")
    raw = payload.encode("utf-8") if isinstance(payload, str) else payload
    if len(raw) > max_bytes:
        raise ValueError("invalid_payload")
    value = json.loads(raw.decode("utf-8"))
    if not isinstance(value, dict):
        raise ValueError("invalid_payload")
    return value


def command_id(value):
    return (isinstance(value, str) and 0 < len(value) <= 128
            and all(32 < ord(char) < 127 for char in value))


def telemetry(sensor, source, seq):
    valid = sensor.last_status == "OK"
    result = {"schema": 1, "seq": seq, "ticks_ms": sensor.last_measurement_ms,
              "valid": valid}
    if source == "imu":
        sample = sensor.last_sample if valid else None
        result["accel_m_s2"] = ({axis: sample["accel"][axis] * 9.80665
                                 for axis in ("x", "y", "z")} if valid else None)
        result["gyro_deg_s"] = ({axis: sample["gyro"][axis]
                                for axis in ("x", "y", "z")} if valid else None)
    elif source == "gps":
        sample = sensor.last_sample if valid else None
        result["fix"] = valid
        result["latitude_deg"] = sample["latitude_deg"] if valid else None
        result["longitude_deg"] = sample["longitude_deg"] if valid else None
    elif source == "optical/tank":
        snapshot = sensor.snapshot()
        result["distance_cm"] = sensor.last_distance_cm if valid else None
        result["voltage_v"] = sensor.last_voltage_v if valid else None
        result["fill_percent"] = snapshot["fill_percent"] if valid else None
    else:
        result["distance_cm"] = sensor.last_distance_cm if valid else None
    if not valid:
        result["error"] = {"TIMEOUT": "timeout", "OUT_OF_RANGE": "out_of_range"}.get(
            sensor.last_status, "no_fix" if sensor.last_status == "NO_FIX" else "read_error")
    if not finite_tree(result):
        raise ValueError("non_finite_telemetry")
    return result
