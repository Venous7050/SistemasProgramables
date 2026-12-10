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
# Archivo: servidor/nautilus_server/bootstrap.py

"""Composición reutilizable; sin bucle de terminal al importar."""
from dataclasses import dataclass
from nautilus_server.config import Settings
from nautilus_server.application.command_service import CommandService
from nautilus_server.application.telemetry_service import TelemetryService
from nautilus_server.adapters.mqtt.client import MQTTClient
from nautilus_server.adapters.mqtt.command_publisher import MQTTCommandPublisher
from nautilus_server.adapters.mqtt.telemetry_subscriber import TelemetrySubscriber
from nautilus_server.adapters.console.telemetry_output import ConsoleOutput
from nautilus_server.adapters.console.command_input import CommandInput


@dataclass
class Server:
    transport: MQTTClient
    commands: CommandService
    telemetry: TelemetryService
    console: CommandInput


def build(settings=None, output=None):
    settings, output = settings or Settings.from_env(), output or ConsoleOutput()
    transport = MQTTClient(settings, output)
    commands = CommandService(MQTTCommandPublisher(transport))
    telemetry = TelemetryService(output, commands, settings.max_json_bytes)
    transport.receiver = TelemetrySubscriber(telemetry).receive
    return Server(transport, commands, telemetry, CommandInput(commands, settings.device_id, output))
