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
# Archivo: firmware/tests/test_optical_level.py

"""Diagnóstico Sharp: aplicación y actuadores detenidos."""
import config
from core.clock import sleep_ms
from core.components import create_optical_level


def main():
    if not config.OPTICAL_LEVEL_TEST_ENABLED or config.OPTICAL_LEVEL_ENABLED:
        raise ValueError('Activar OPTICAL_LEVEL_TEST_ENABLED y desactivar OPTICAL_LEVEL_ENABLED')
    sensor = create_optical_level()
    try:
        sensor.setup()
        print('[ÓPTICO] Esperando lecturas; Ctrl+C para terminar')
        while True:
            count = sensor.measurement_count
            sensor.update()
            if count != sensor.measurement_count:
                print('[ÓPTICO]', sensor.snapshot())
            sleep_ms(config.LOOP_INTERVAL_MS)
    except KeyboardInterrupt:
        print('[ÓPTICO] Fin del diagnóstico')
    finally:
        sensor.shutdown()


if __name__ == '__main__':
    main()
