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
# Archivo: firmware/core/mqtt/command_subscriber.py

"""Recepción por dispositivo; payloads malformados nunca alcanzan las HAL."""
from core.mqtt.serializer import decode
from core.log import log


class CommandSubscriber:
    def __init__(self, device_id, service, max_bytes=1024):
        self.prefix = "nautilus/v1/" + device_id + "/command/"
        self.service = service
        self.max_bytes = max_bytes

    def receive(self, topic, payload, retained=False, qos=1):
        try:
            topic = topic.decode("utf-8") if isinstance(topic, bytes) else topic
            if not topic.startswith(self.prefix) or retained or qos != 1:
                raise ValueError("topic, retained command or qos")
            actuator = topic[len(self.prefix):]
            if not actuator or "/" in actuator:
                raise ValueError("topic")
            self.service.handle(actuator, decode(payload, self.max_bytes))
        except (ValueError, UnicodeError, TypeError) as error:
            log("WARN", "MQTT comando descartado: {}".format(error))
