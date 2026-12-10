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
# Archivo: servidor/mqtt_bridge.py

"""python3 servidor/mqtt_bridge.py: terminal MQTT NAUTILUS."""
from nautilus_server.bootstrap import build


def main():
    server = build()
    try:
        server.transport.start()
        server.console.run()
    finally:
        server.transport.stop()


if __name__ == "__main__":
    main()
