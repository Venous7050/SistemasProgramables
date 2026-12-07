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
# Archivo: firmware/tests/test_ultrasonic.py

"""Prueba manual Thonny de Trigger/Echo, nunca ejecutada al arrancar.

Verificar modelo y tensión Echo: no conectar Echo de 5 V directamente a ESP32.
Las variantes UART no son compatibles. Ctrl+C termina e intenta dejar Trigger LOW.
"""

import config
from core.clock import sleep_ms
from core.components import create_ultrasonics


def main():
    if config.ULTRASONIC_TEST_ENABLED is not True:
        raise ValueError("Habilitar explícitamente ULTRASONIC_TEST_ENABLED")
    print("Aplicación normal detenida. Elegir A frontal / B recipiente / C ambos")
    choice = input("A/B/C: ").strip().upper()
    if choice not in ("A", "B", "C"):
        raise ValueError("Selección inválida")
    sensors = create_ultrasonics(front_enabled=choice in ("A", "C"),
                                tank_enabled=choice in ("B", "C"))
    counts = [0, 0]
    try:
        sensors.init()
        print("Midiendo; Ctrl+C para terminar. Configuración:")
        print("Echo timeout us:", config.ULTRASONIC_ECHO_TIMEOUT_US,
              "intervalo ms:", config.ULTRASONIC_INTERVAL_MS,
              "separación ms:", config.ULTRASONIC_MIN_TRIGGER_INTERVAL_MS)
        while True:
            sensors.update()
            for index, (name, sensor) in enumerate((
                    ("FRONT", sensors.front_sensor), ("TANK", sensors.tank_sensor))):
                if sensor is None or sensor.measurement_count == counts[index]:
                    continue
                counts[index] = sensor.measurement_count
                if sensor.last_status == sensor.OK:
                    print("[{}] Distancia: {:.1f} cm".format(name, sensor.last_distance_cm))
                    if name == "TANK":
                        percent = sensors.snapshot()["fill_percent"]
                        if percent is not None:
                            print("[TANK] Llenado estimado: {:.1f} %".format(percent))
                else:
                    print("[{}] Sin eco valido: {} ({})".format(
                        name, sensor.last_status, sensor.last_error))
            sleep_ms(10)
    except KeyboardInterrupt:
        print("Diagnóstico interrumpido")
    finally:
        sensors.deinit()


if __name__ == "__main__":
    main()
