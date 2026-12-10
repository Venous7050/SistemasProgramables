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
# Archivo: servidor/nautilus_server/ports/telemetry_output.py

from typing import Protocol


class TelemetryOutput(Protocol):
    def show(self, event: dict) -> None: ...
    def error(self, topic: str, reason: str) -> None: ...
