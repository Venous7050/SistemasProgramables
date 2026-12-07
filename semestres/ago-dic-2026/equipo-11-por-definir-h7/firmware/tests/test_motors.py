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
# Archivo: firmware/tests/test_motors.py

"""Diagnóstico exclusivamente manual. Vehículo inmovilizado, hélices libres.

Verificar antes el puente H: cuatro entradas PWM, HIGH activo, LOW/LOW = paro
sin freno. No es universal. Motores con alimentación externa; lógica de 3.3 V.
"""

import config
from core.clock import sleep_ms
from core.components import create_motor_driver


def exercise(motors, name, movement, speeds=(20,)):
    """Confirmación por caso, siempre con motores parados mientras se espera."""
    motors.stop()
    if input(name + " — escribir SI para ejecutar: ").strip() != "SI":
        print("Omitido")
        return
    if any(speed > config.MOTOR_MAX_SPEED for speed in speeds):
        print("Omitido: secuencia supera MOTOR_MAX_SPEED")
        return
    try:
        movement(speeds[0])
        for speed in speeds:
            motors.set_speed(speed)
            # Segmentos breves; solo un comando de movimiento renueva timeout.
            # Cada renovación ocurre antes del vencimiento configurado.
            for _ in range(15):
                motors.update()
                sleep_ms(20)
                motors.update()
                movement()  # Renovación explícita, nunca desde set_speed.
        print("Solicitado:", motors.requested_directions,
              "Aplicado:", motors.applied_directions)
    finally:
        motors.stop()


def main():
    if config.MOTORS_TEST_ENABLED is not True:
        raise ValueError("Habilitar explícitamente MOTORS_TEST_ENABLED")
    if config.MOTORS_ENABLED:
        raise ValueError("Para diagnóstico usar MOTORS_ENABLED = False")
    if config.MOTOR_COMMAND_TIMEOUT_MS <= 20:
        raise ValueError("El diagnóstico requiere timeout mayor que 20 ms")
    print("Vehículo inmovilizado; hélices libres de obstáculos.")
    print("Rotaciones: verificar sentidos opuestos; 25/50/75% requieren cuidado.")
    motors = create_motor_driver()
    try:
        motors.init()
        cases = (
            ("A1 Izquierdo adelante", motors.left_forward),
            ("A2 Izquierdo atrás", motors.left_reverse),
            ("A3 Derecho adelante", motors.right_forward),
            ("A4 Derecho atrás", motors.right_reverse),
            ("B1 Adelante", motors.forward),
            ("B2 Atrás", motors.reverse),
            ("B3 Giro suave izquierda", motors.turn_left),
            ("B4 Giro suave derecha", motors.turn_right),
            ("C1 Rotación izquierda", motors.rotate_left),
            ("C2 Rotación derecha", motors.rotate_right),
        )
        for name, movement in cases:
            exercise(motors, name, movement)
        for name, movement in (("D1 PWM adelante", motors.forward),
                               ("D2 PWM rotación izquierda", motors.rotate_left),
                               ("D3 PWM rotación derecha", motors.rotate_right)):
            exercise(motors, name + " 25/50/75%", movement, (25, 50, 75))
    finally:
        # deinit intenta todas las salidas y libera PWM aunque alguna falle.
        motors.deinit()


if __name__ == "__main__":
    main()
