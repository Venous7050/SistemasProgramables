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
# Archivo: servidor/nautilus_server/adapters/mqtt/command_publisher.py

"""No almacenar ni retener órdenes cuando falta enlace."""
import json


class MQTTCommandPublisher:
    def __init__(self, transport):
        self.transport = transport

    def publish_command(self, device_id, actuator, payload):
        raw = json.dumps(payload, allow_nan=False, separators=(",", ":")).encode("utf-8")
        if len(raw) > self.transport.settings.max_json_bytes:
            raise ValueError("JSON demasiado grande")
        with self.transport.lock:
            if not self.transport.connected.is_set() or not self.transport.client.is_connected():
                raise ConnectionError("MQTT desconectado; orden no enviada")
            result = self.transport.client.publish(
                f"nautilus/v1/{device_id}/command/{actuator}", raw, qos=1, retain=False)
            if result.rc:
                raise ConnectionError("Publicación MQTT fallida: " + str(result.rc))
