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
# Archivo: servidor/nautilus_server/application/telemetry_service.py

"""Validar todas las fuentes y sellar recepción UTC sin detener el consumidor."""
from datetime import datetime, timezone
from nautilus_server.config import topic_segment
from nautilus_server.application.contracts import decode, validate_event
from nautilus_server.ports.telemetry_output import TelemetryOutput


class TelemetryService:
    def __init__(self, output: TelemetryOutput, commands=None, max_json_bytes=1024):
        self.output, self.commands = output, commands
        self.max_json_bytes = max_json_bytes

    def receive(self, topic, payload):
        try:
            parts = topic.split("/")
            if len(parts) < 4 or parts[:2] != ["nautilus", "v1"] or not topic_segment(parts[2]):
                raise ValueError("invalid topic")
            resource = "/".join(parts[3:])
            data = decode(payload, self.max_json_bytes)
            validate_event(resource, data)
            event = {"device_id": parts[2], "resource": resource, "payload": data,
                     "received_at": datetime.now(timezone.utc).isoformat()}
            if resource == "ack" and self.commands is not None:
                self.commands.record_ack(parts[2], data)
            self.output.show(event)
            return event
        except (ValueError, UnicodeError, TypeError, KeyError, RecursionError, OverflowError) as error:
            self.output.error(topic, str(error))
            return None
