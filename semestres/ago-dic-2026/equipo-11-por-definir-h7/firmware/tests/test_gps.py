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
# Archivo: firmware/tests/test_gps.py

"""Diagnóstico GPS con aplicación y actuadores detenidos en Thonny."""
import config
from core.clock import sleep_ms
from core.components import create_gps


def main():
    if not config.GPS_TEST_ENABLED or config.GPS_ENABLED:
        raise ValueError('Habilitar GPS_TEST_ENABLED y deshabilitar GPS_ENABLED')
    gps = create_gps()
    try:
        gps.setup()
        print('[GPS] Esperando NMEA GGA; Ctrl+C para terminar')
        while True:
            count = gps.measurement_count
            gps.update()
            if count != gps.measurement_count:
                print('[GPS]', gps.last_status, gps.last_error,
                      gps.last_sample if gps.last_status == gps.OK else None,
                      'edad fix ms:', gps.age_ms())
            sleep_ms(config.LOOP_INTERVAL_MS)
    except KeyboardInterrupt:
        print('[GPS] Fin del diagnóstico')
    finally:
        gps.shutdown()


if __name__ == '__main__':
    main()
