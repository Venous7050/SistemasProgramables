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
# Archivo: firmware/main.py

"""Punto de entrada ejecutado automáticamente por MicroPython."""

from app import App
from core.log import log
from core.components import register_components


def main():
    application = None
    try:
        application = App()
        register_components(application)
        application.run()
    except KeyboardInterrupt:
        log("INFO", "Arranque interrumpido")
    except BaseException as error:
        log("ERROR", "Error fatal: {}".format(error))
    finally:
        if application is not None:
            application.shutdown()


if __name__ == "__main__":
    main()
