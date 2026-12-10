# ============================================
# Proyecto:  Cuchara estabilizadora
# Archivo:   esp32_cam.py
# Objetivo:  Leer el MPU6050 y transmitir inclinación y movimiento por UART.
# Equipo:    Jorge Juan Antonio Flores Rodríguez (23241113)
#            Brandon Imanol Ramírez López (23241111)
# Materia:   Sistemas Programables — ISC TecNM León
# Semestre:  ago-dic-2026
# ============================================

from machine import Pin, I2C
from time import sleep_ms
from math import atan2, sqrt, pi
from struct import unpack

# ==========================================
# CONFIGURACION MPU6050
# ==========================================

MPU = 0x68

FILTRO = 0.85

TIEMPO_LECTURA = 5

# ==========================================
# INICIAR SENSOR
# ==========================================

def iniciar_mpu():

    sensor = I2C(
        0,
        sda=Pin(13),
        scl=Pin(14),
        freq=100000
    )

    if MPU not in sensor.scan():

        raise OSError("MPU6050 no detectado")

    # Activar MPU6050

    sensor.writeto_mem(MPU, 0x6B, b'\x00')

    # Configurar acelerometro

    sensor.writeto_mem(MPU, 0x1C, b'\x00')

    # Configurar giroscopio

    sensor.writeto_mem(MPU, 0x1B, b'\x00')

    # Filtro interno del MPU

    sensor.writeto_mem(MPU, 0x1A, b'\x03')

    sleep_ms(100)

    return sensor

# ==========================================
# LECTURA DEL MPU6050
# ==========================================

def leer_mpu():

    datos = i2c.readfrom_mem(
        MPU, 0x3B, 14
    )

    ax, ay, az, temp, gx, gy, gz = unpack(
        ">7h", datos
    )

    # Calcular angulos

    x = atan2(
        ay,
        sqrt(ax**2 + az**2)
    ) * 180 / pi

    y = atan2(
        -ax,
        sqrt(ay**2 + az**2)
    ) * 180 / pi

    # Calcular intensidad del movimiento

    movimiento = sqrt(
        gx**2 + gy**2 + gz**2
    ) / 131

    return x, y, movimiento

# ==========================================
# INICIAR Y CALIBRAR MPU
# ==========================================

print("Cuchara estabilizadora - ESP32 CAM")

while True:

    try:

        i2c = iniciar_mpu()

        print("MPU6050 detectado")

        print("Mantener el mango quieto y nivelado")

        sleep_ms(3000)

        suma_x = 0
        suma_y = 0

        for i in range(100):

            x, y, movimiento = leer_mpu()

            suma_x += x
            suma_y += y

            sleep_ms(10)

        referencia_x = suma_x / 100

        referencia_y = suma_y / 100

        print("Calibracion terminada")

        break

    except OSError as error:

        print("ERROR_MPU", error, sep=",")

        sleep_ms(500)

# ==========================================
# VARIABLES DEL FILTRO
# ==========================================

filtro_x = 0
filtro_y = 0

# ==========================================
# CICLO PRINCIPAL
# ==========================================

while True:

    try:

        # Leer informacion del MPU

        x, y, movimiento = leer_mpu()

        # Restar posicion inicial

        x -= referencia_x
        y -= referencia_y

        # Filtrado rapido

        filtro_x = (
            filtro_x * (1 - FILTRO)
            + x * FILTRO
        )

        filtro_y = (
            filtro_y * (1 - FILTRO)
            + y * FILTRO
        )

        # Enviar datos a la ESP32 normal

        print(
            "MPU,{:.2f},{:.2f},{:.2f}".format(
                filtro_x,
                filtro_y,
                movimiento
            )
        )

        sleep_ms(TIEMPO_LECTURA)

    except OSError as error:

        print("ERROR_MPU", error, sep=",")

        # Recuperar comunicacion con el MPU

        while True:

            sleep_ms(200)

            try:

                i2c = iniciar_mpu()

                x, y, movimiento = leer_mpu()

                filtro_x = x - referencia_x
                filtro_y = y - referencia_y

                print("MPU RECONECTADO")

                break

            except OSError as error:

                print("ERROR_MPU", error, sep=",")
