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
# Archivo: servidor/nautilus_server/application/command_service.py

"""Publicación de intenciones; historial acotado de ACK sin regresión por orden."""
from collections import OrderedDict
from threading import RLock
from uuid import uuid4
from nautilus_server.config import topic_segment
from nautilus_server.application.contracts import validate_command
from nautilus_server.ports.command_publisher import CommandPublisher


class CommandService:
    def __init__(self, publisher: CommandPublisher, history_limit=256):
        self.publisher = publisher
        self.history_limit = history_limit
        self.history = OrderedDict()
        self.lock = RLock()

    def send(self, device_id, actuator, **fields):
        if not topic_segment(device_id):
            raise ValueError("device_id inválido")
        payload = dict(fields, schema=1, command_id="cmd-" + uuid4().hex)
        validate_command(actuator, payload)
        key = (device_id, payload["command_id"])
        with self.lock:
            self.history[key] = {"command": payload, "actuator": actuator,
                                 "results": [], "acks": [], "result": None}
            while len(self.history) > self.history_limit:
                self.history.popitem(last=False)
        try:
            self.publisher.publish_command(device_id, actuator, payload)
        except Exception:
            with self.lock:
                self.history.pop(key, None)
            raise
        return payload["command_id"]

    def record_ack(self, device_id, ack):
        # Conservar los resultados observados; duplicate no cambia la ejecución.
        key = (device_id, ack["command_id"])
        ranks = {"accepted": 1, "applied": 2, "completed": 3, "rejected": 3, "failed": 4}
        with self.lock:
            item = self.history.get(key)
            if item is None or item["actuator"] != ack["actuator"]:
                return
            result = ack["result"]
            if result not in item["results"]:
                item["results"].append(result)
            if len(item["acks"]) < 16:
                item["acks"].append(dict(ack))
            if ranks.get(result, 0) > ranks.get(item["result"], 0):
                item["result"] = result
