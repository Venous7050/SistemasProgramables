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
# Archivo: firmware/tests/test_pump.py

"""Diagnóstico MANUAL en Thonny; primera ejecución sin bomba en contactos.

Detener main.py antes de ejecutar. Este archivo nunca se importa al arrancar.
"""

import config
from hal.pump_relay import PumpRelay
from core.clock import sleep_ms


def main():
    if config.PUMP_TEST_ENABLED is not True:
        raise ValueError("Habilitar PUMP_TEST_ENABLED explícitamente en config.py")
    if type(config.PUMP_RELAY_PIN) is not int or config.PUMP_RELAY_PIN < 0:
        raise ValueError("Configurar y validar el GPIO de la placa")
    duration = config.PUMP_TEST_ON_MS
    if type(duration) is not int or not 0 < duration <= config.PUMP_MAX_ON_MS:
        raise ValueError("Duración de prueba inválida")
    pump = PumpRelay(config.PUMP_RELAY_PIN, config.PUMP_RELAY_ACTIVE_LOW,
                     config.PUMP_MAX_ON_MS)
    try:
        pump.init()
        print("Estado inicial is_on:", pump.is_on)
        pump.on()
        # Mantener update atendido mientras transcurre el intervalo de prueba.
        remaining = duration
        while remaining > 0:
            interval = min(20, remaining)
            sleep_ms(interval)
            pump.update()
            remaining -= interval
        pump.off()
        print("Estado final is_on:", pump.is_on)
    finally:
        pump.deinit()


if __name__ == "__main__":
    main()
