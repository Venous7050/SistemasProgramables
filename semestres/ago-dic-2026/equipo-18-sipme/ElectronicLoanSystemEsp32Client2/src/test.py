# ============================================
# Proyecto:  SIPME - Sistema Inteligente de Prestamo de Material Electronico
# Archivo:   test.py
# Objetivo:  Script de prueba manual de pulsos PWM para servomotores 360 grados.
# Equipo:    Christian de Jesus Ramirez Ramos (23240405), Diego Sanchez Arista (23241079), Mauricio Fernando Salcedo Olivares (23241151)
# Materia:   Sistemas Programables — ISC TecNM León
# Semestre:  ago-dic-2026
# ============================================

from machine import Pin, PWM
import time

# Configurar el pin PWM a 50 Hz
servo = PWM(Pin(19))
servo.freq(50)

# Función auxiliar para enviar el ancho de pulso en microsegundos (us)
def set_servo_us(us):
    # En MicroPython, duty_ns() acepta nanosegundos (us * 1000)
    servo.duty_ns(us * 1000)

try:
    print("Girando en un sentido...")
    set_servo_us(1300)  # Menor a 1500 us
    time.sleep(2)

    print("Deteniendo...")
    set_servo_us(1500)  # Zona de paro / neutral
    time.sleep(1)

    print("Girando en sentido contrario...")
    set_servo_us(1700)  # Mayor a 1500 us
    time.sleep(2)

    print("Deteniendo motor...")
    set_servo_us(1500)

except KeyboardInterrupt:
    set_servo_us(1500)
    servo.deinit()
