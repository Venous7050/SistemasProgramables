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
# Archivo: servidor/nautilus_server/adapters/console/telemetry_output.py

import json
from threading import Lock


class ConsoleOutput:
    def __init__(self):
        self.lock = Lock()

    def show(self, event):
        with self.lock:
            print(json.dumps(event, ensure_ascii=False, allow_nan=False), flush=True)

    def error(self, topic, reason):
        with self.lock:
            print(f"ERROR [{topic}] {reason}", flush=True)
