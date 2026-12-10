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
# Archivo: servidor/nautilus_server/config.py

"""Configuración por entorno; importar este módulo no abre conexiones."""
import os
from dataclasses import dataclass


def topic_segment(value):
    return isinstance(value, str) and 0 < len(value) <= 128 and all(
        char.isascii() and (char.isalnum() or char in "-_") for char in value)


@dataclass(frozen=True)
class Settings:
    host: str = "127.0.0.1"
    port: int = 1883
    user: str = ""
    password: str = ""
    client_id: str = "nautilus-console-01"
    device_id: str = "nautilus-01"
    keepalive: int = 30
    max_json_bytes: int = 1024

    def __post_init__(self):
        if not self.host or not 1 <= self.port <= 65535:
            raise ValueError("MQTT_HOST/MQTT_PORT inválido")
        if not topic_segment(self.device_id) or not topic_segment(self.client_id):
            raise ValueError("Identidad MQTT inválida")
        if self.keepalive < 2 or not 64 <= self.max_json_bytes <= 65536:
            raise ValueError("Keepalive/tamaño MQTT inválido")

    @classmethod
    def from_env(cls):
        return cls(host=os.getenv("MQTT_HOST", "127.0.0.1"),
                   port=int(os.getenv("MQTT_PORT", "1883")),
                   user=os.getenv("MQTT_USER", ""), password=os.getenv("MQTT_PASSWORD", ""),
                   client_id=os.getenv("MQTT_CLIENT_ID", "nautilus-console-01"),
                   device_id=os.getenv("MQTT_DEVICE_ID", "nautilus-01"),
                   keepalive=int(os.getenv("MQTT_KEEPALIVE", "30")),
                   max_json_bytes=int(os.getenv("MQTT_MAX_JSON_BYTES", "1024")))
