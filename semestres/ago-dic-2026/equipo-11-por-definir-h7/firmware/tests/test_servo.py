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
# Archivo: firmware/tests/test_servo.py

"""Diagnóstico manual SG90 en Thonny. Nunca importado por el arranque.

Desacoplar primero el mecanismo o asegurar recorrido libre. Alimentación
adecuada externa, no desde GPIO. Interrumpir MicroPython no fija el eje: al
cesar pulsos puede perderse torque de retención. No hay lectura de posición.
"""

import config
from core.clock import sleep_ms
from core.components import create_servo


def move(servo, label, angle, action=None):
    if not config.SERVO_MIN_ANGLE <= angle <= config.SERVO_MAX_ANGLE:
        print("Omitido fuera de rango:", label, angle)
        return
    if input("{} ({} grados). Escribir SI: ".format(label, angle)).strip() != "SI":
        print("Omitido")
        return
    if action is None:
        servo.set_angle(angle)
    else:
        action()
    servo.update()
    sleep_ms(300)
    print("Objetivo solicitado (no medido):", servo.target_angle)


def main():
    if config.SERVO_TEST_ENABLED is not True:
        raise ValueError("Habilitar explícitamente SERVO_TEST_ENABLED")
    if config.SERVO_ENABLED:
        raise ValueError("Para diagnóstico mantener SERVO_ENABLED = False")
    print("A: GPIO", config.SERVO_PIN, "PWM Hz", config.SERVO_PWM_FREQUENCY_HZ)
    print("Pulsos us:", config.SERVO_MIN_PULSE_US, config.SERVO_MAX_PULSE_US)
    print("Rango grados:", config.SERVO_MIN_ANGLE, config.SERVO_MAX_ANGLE)
    print("Posición inicial:", config.SERVO_INITIAL_ANGLE)
    print("Una posición inicial configurada puede provocar movimiento inmediato.")
    if input("Inicializar, con recorrido libre: escribir SI: ").strip() != "SI":
        return
    servo = create_servo()
    try:
        servo.init()  # Valida todos los parámetros antes de configurar GPIO/PWM.
        print("Inicializado:", servo.is_initialized, "Objetivo:", servo.target_angle)
        if input("¿Sin movimientos inesperados? SI para continuar: ").strip() != "SI":
            return
        for label, angle in (("B Centro", config.SERVO_CENTER_ANGLE),
                             ("B 60", 60), ("B 90", 90), ("B 120", 120),
                             ("B Regresar al centro", config.SERVO_CENTER_ANGLE)):
            move(servo, label, angle)
        if config.SERVO_OPEN_ANGLE is None or config.SERVO_CLOSED_ANGLE is None:
            print("C omitida: apertura y cierre pendientes de calibración")
        else:
            move(servo, "C Abrir", config.SERVO_OPEN_ANGLE, servo.open)
            move(servo, "C Cerrar", config.SERVO_CLOSED_ANGLE, servo.close)
        print("D: pasos manuales de 5 grados, sin barridos; detener ante esfuerzo.")
        while True:
            choice = input("+ / - para proponer un paso; otra tecla termina: ").strip()
            if choice not in ("+", "-"):
                break
            if servo.target_angle is None:
                print("Primero enviar una posición conocida con la prueba B")
                continue
            angle = servo.target_angle + (5 if choice == "+" else -5)
            move(servo, "D Paso manual", angle)
    finally:
        servo.deinit()
        print("PWM liberado; no se garantiza una posición física retenida")


if __name__ == "__main__":
    main()
