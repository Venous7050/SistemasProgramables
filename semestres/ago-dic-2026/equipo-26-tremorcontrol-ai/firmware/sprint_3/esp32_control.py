# ============================================
# Proyecto: Cuchara estabilizadora (Equipo 26)
# Archivo: esp32_control.py
# Objetivo: Control de servos, sensores, autorizacion y telemetria
# Equipo: Jorge Juan Antonio Flores Rodríguez (23241113)
#         Brandon Imanol Ramírez López (23241111)
# Materia: Sistemas Programables — ISC TecNM León
# Semestre: ago-dic-2026
# ============================================

# ======================================================
# Cuchara estabilizadora - ESP32 NORMAL
# ESTABILIZACION + AUTORIZACION + TELEMETRIA
# ======================================================

from machine import Pin, PWM, UART, time_pulse_us
from time import sleep_ms, sleep_us, ticks_ms, ticks_diff
import sys
import select
import json

# ======================================================
# UART ESP32-CAM
# ======================================================

uart = UART(
    2,
    baudrate=115200,
    rx=16,
    tx=17,
    timeout=0,
    rxbuf=4096
)

# ======================================================
# SERVOMOTORES
# ======================================================

servo_x = PWM(Pin(14), freq=50, duty_u16=0)
servo_y = PWM(Pin(13), freq=50, duty_u16=0)

CENTRO_X = 1500
CENTRO_Y = 1500

MIN_X = 1200
MAX_X = 1800

MIN_Y = 1200
MAX_Y = 1800

SIGNO_X = -1
SIGNO_Y = 1

INTERCAMBIAR_EJES = True

# Sensibilidad en microsegundos por grado

GANANCIA_X = 12.0
GANANCIA_Y = 12.0

ZONA_MUERTA = 0.20

# Maximo cambio cada 20 ms

PASO_X = 60
PASO_Y = 60

TIEMPO_CORRECCION = 20

TIMEOUT_MPU = 500

# ======================================================
# ULTRASONICO
# ======================================================

trig = Pin(27, Pin.OUT)
echo = Pin(26, Pin.IN)

trig.value(0)

DISTANCIA_AGARRE = 10
DISTANCIA_ALERTA = 14

TIEMPO_ULTRASONICO = 65

# ======================================================
# PIR
# ======================================================

pir = Pin(25, Pin.IN)

TIEMPO_PIR = 60000
TIEMPO_INACTIVIDAD = 10000
DURACION_ALARMA = 10000

# ======================================================
# LED Y BUZZER
# ======================================================

rojo = Pin(18, Pin.OUT)
verde = Pin(19, Pin.OUT)

buzzer = PWM(
    Pin(23),
    freq=2000,
    duty_u16=0
)

def color(r, g):

    rojo.value(r)
    verde.value(g)


def sonido(valor):

    if buzzer.duty_u16() != valor:

        buzzer.duty_u16(valor)

# ======================================================
# FUNCIONES DE CONTROL
# ======================================================

def limitar(valor, minimo, maximo):

    return max(minimo, min(maximo, valor))


def mover_servo(servo, pulso):

    duty = int(pulso * 65535 / 20000)

    servo.duty_u16(duty)


def aproximar(actual, objetivo, paso):

    diferencia = objetivo - actual

    diferencia = limitar(
        diferencia,
        -paso,
        paso
    )

    return actual + diferencia


def detener_servos():

    servo_x.duty_u16(0)
    servo_y.duty_u16(0)


def pulso_a_angulo(pulso):

    return round(
        limitar(
            (pulso - 1000) * 180 / 1000,
            0,
            180
        ),
        2
    )

# ======================================================
# MEDICION ULTRASONICA
# ======================================================

def medir_distancia():

    trig.value(0)
    sleep_us(2)

    trig.value(1)
    sleep_us(10)

    trig.value(0)

    try:

        tiempo = time_pulse_us(
            echo,
            1,
            6000
        )

        if tiempo <= 0:

            return -1

        return tiempo * 0.0343 / 2

    except OSError:

        return -1

# ======================================================
# VARIABLES
# ======================================================

pulso_x = CENTRO_X
pulso_y = CENTRO_Y

angulo_x = 0.0
angulo_y = 0.0

movimiento_mpu = 0.0

distancia = -1

autorizado = False
sesion = False

mano_agarrada = False
uso_iniciado = False

datos_recibidos = False
servos_activos = False

lecturas_cerca = 0
lecturas_lejos = 0
lecturas_invalidas = 0

alarma = False

buffer = b""
buffer_usb = ""

inicio = ticks_ms()

ultimo_dato = inicio
ultimo_movimiento = inicio

ultima_distancia = inicio
ultima_correccion = inicio
ultima_impresion = inicio

estado = "BLOQUEADO"

poll = select.poll()

poll.register(
    sys.stdin,
    select.POLLIN
)

# ======================================================
# ARRANQUE
# ======================================================

color(1, 0)
sonido(0)
detener_servos()

print("==============================")
print("Cuchara estabilizadora")
print("ESTABILIZACION PWM DIRECTA")
print("==============================")
print("SERVO X GPIO 14")
print("SERVO Y GPIO 13")
print("FRECUENCIA X:", servo_x.freq())
print("FRECUENCIA Y:", servo_y.freq())
print("ESPERANDO MPU Y AUTORIZACION")
print("==============================")

# ======================================================
# CICLO PRINCIPAL
# ======================================================

try:

    while True:

        ahora = ticks_ms()

        # ==============================================
        # RECIBIR MPU6050
        # ==============================================

        if uart.any():

            datos = uart.read()

            if datos:

                buffer += datos

                while b"\n" in buffer:

                    linea, buffer = buffer.split(
                        b"\n",
                        1
                    )

                    try:

                        partes = (
                            linea.decode()
                            .strip()
                            .split(",")
                        )

                        if (
                            partes[0] == "MPU"
                            and len(partes) == 4
                        ):

                            x = float(partes[1])
                            y = float(partes[2])
                            mov = float(partes[3])

                            if (
                                -180 <= x <= 180
                                and -180 <= y <= 180
                                and 0 <= mov <= 500
                            ):

                                angulo_x = x
                                angulo_y = y

                                movimiento_mpu = mov

                                ultimo_dato = ticks_ms()

                                datos_recibidos = True

                        elif partes[0] == "ERROR_MPU":

                            datos_recibidos = False

                    except (ValueError, UnicodeError):

                        pass

                if len(buffer) > 512:

                    buffer = b""

        ahora = ticks_ms()

        comunicacion = (
            datos_recibidos
            and ticks_diff(
                ahora,
                ultimo_dato
            ) < TIMEOUT_MPU
        )

        # ==============================================
        # AUTORIZACION WEB
        # ==============================================

        for _ in range(64):

            eventos = poll.poll(0)

            if not eventos:

                break

            if not eventos[0][1] & select.POLLIN:

                break

            caracter = sys.stdin.read(1)

            if not caracter:

                break

            if caracter == "\n":

                comando = buffer_usb.strip()

                buffer_usb = ""

                if comando == "TC,ARM":

                    if comunicacion:

                        autorizado = True
                        sesion = True

                        uso_iniciado = mano_agarrada

                        ultimo_movimiento = ticks_ms()

                        print("SESION ACTIVADA")

                    else:

                        print("AUTORIZACION RECHAZADA: SIN MPU")

                elif comando == "TC,END":

                    autorizado = False
                    sesion = False

                    uso_iniciado = False

                    servos_activos = False
                    alarma = False

                    detener_servos()

                    sonido(0)

                    color(1, 0)

                    print("SESION FINALIZADA")

            elif caracter != "\r":

                if len(buffer_usb) < 100:

                    buffer_usb += caracter

                else:

                    buffer_usb = ""

        ahora = ticks_ms()

        # ==============================================
        # ESTABILIZACION DE LA CUCHARA
        # ==============================================

        if autorizado and sesion and comunicacion:

            if not servos_activos:

                pulso_x = CENTRO_X
                pulso_y = CENTRO_Y

                mover_servo(
                    servo_x,
                    pulso_x
                )

                mover_servo(
                    servo_y,
                    pulso_y
                )

                servos_activos = True

                ultima_correccion = ahora

            if ticks_diff(
                ahora,
                ultima_correccion
            ) >= TIEMPO_CORRECCION:

                if INTERCAMBIAR_EJES:

                    correccion_x = angulo_y
                    correccion_y = angulo_x

                else:

                    correccion_x = angulo_x
                    correccion_y = angulo_y

                if abs(correccion_x) < ZONA_MUERTA:

                    correccion_x = 0

                if abs(correccion_y) < ZONA_MUERTA:

                    correccion_y = 0

                objetivo_x = CENTRO_X + (
                    SIGNO_X
                    * GANANCIA_X
                    * correccion_x
                )

                objetivo_y = CENTRO_Y + (
                    SIGNO_Y
                    * GANANCIA_Y
                    * correccion_y
                )

                objetivo_x = limitar(
                    objetivo_x,
                    MIN_X,
                    MAX_X
                )

                objetivo_y = limitar(
                    objetivo_y,
                    MIN_Y,
                    MAX_Y
                )

                pulso_x = aproximar(
                    pulso_x,
                    objetivo_x,
                    PASO_X
                )

                pulso_y = aproximar(
                    pulso_y,
                    objetivo_y,
                    PASO_Y
                )

                mover_servo(
                    servo_x,
                    pulso_x
                )

                mover_servo(
                    servo_y,
                    pulso_y
                )

                ultima_correccion = ahora

        else:

            if servos_activos:

                detener_servos()

                servos_activos = False

        # ==============================================
        # ULTRASONICO INDEPENDIENTE
        # ==============================================

        if ticks_diff(
            ahora,
            ultima_distancia
        ) >= TIEMPO_ULTRASONICO:

            ultima_distancia = ahora

            nueva_distancia = medir_distancia()

            if nueva_distancia >= 2:

                distancia = nueva_distancia

                lecturas_invalidas = 0

                if distancia <= DISTANCIA_AGARRE:

                    lecturas_cerca = min(
                        lecturas_cerca + 1,
                        2
                    )

                    lecturas_lejos = 0

                    if lecturas_cerca >= 2:

                        mano_agarrada = True

                        if sesion:

                            uso_iniciado = True

                elif distancia >= DISTANCIA_ALERTA:

                    lecturas_cerca = 0

                    lecturas_lejos = min(
                        lecturas_lejos + 1,
                        4
                    )

                    if lecturas_lejos >= 4:

                        mano_agarrada = False

                else:

                    lecturas_cerca = 0
                    lecturas_lejos = 0

            else:

                lecturas_cerca = 0
                lecturas_lejos = 0

                lecturas_invalidas = min(
                    lecturas_invalidas + 1,
                    12
                )

                if lecturas_invalidas >= 12:

                    distancia = -1

                    mano_agarrada = False

        # ==============================================
        # PIR
        # ==============================================

        ahora = ticks_ms()

        movimiento_pir = pir.value()

        pir_listo = (
            ticks_diff(
                ahora,
                inicio
            ) >= TIEMPO_PIR
        )

        if (
            movimiento_pir == 1
            or mano_agarrada
            or (
                comunicacion
                and movimiento_mpu > 5
            )
        ):

            ultimo_movimiento = ahora

        tiempo_quieto = ticks_diff(
            ahora,
            ultimo_movimiento
        )

        # ==============================================
        # ESTADOS Y ALERTAS
        # ==============================================

        alarma = False

        if not autorizado:

            estado = "BLOQUEADO"

        elif not comunicacion:

            estado = "SIN MPU"

        elif mano_agarrada:

            estado = "ACTIVO"

        elif (
            pir_listo
            and tiempo_quieto >= TIEMPO_INACTIVIDAD
        ):

            if tiempo_quieto < (
                TIEMPO_INACTIVIDAD
                + DURACION_ALARMA
            ):

                estado = "ALERTA INACTIVIDAD"

                alarma = True

            else:

                estado = "SIN MOVIMIENTO"

        elif uso_iniciado:

            estado = "ALERTA"

            alarma = True

        else:

            estado = "AUTORIZADO"

        # ==============================================
        # LED Y BUZZER
        # ==============================================

        if estado == "ACTIVO":

            color(0, 1)
            sonido(0)

        elif estado == "ALERTA":

            color(1, 0)

            if ticks_diff(
                ahora,
                inicio
            ) % 400 < 200:

                sonido(32768)

            else:

                sonido(0)

        elif estado == "ALERTA INACTIVIDAD":

            color(1, 0)
            sonido(32768)

        else:

            color(1, 0)
            sonido(0)

        # ==============================================
        # TELEMETRIA WEB
        # ==============================================

        if ticks_diff(
            ahora,
            ultima_impresion
        ) >= 200:

            datos = {

                "x": round(angulo_x, 2),

                "y": round(angulo_y, 2),

                "movimiento": round(
                    movimiento_mpu,
                    2
                ),

                "servo_x": pulso_a_angulo(
                    pulso_x
                ),

                "servo_y": pulso_a_angulo(
                    pulso_y
                ),

                "pulso_x": round(pulso_x),

                "pulso_y": round(pulso_y),

                "distancia": round(
                    distancia,
                    2
                ),

                "estado": estado,

                "comunicacion": comunicacion,

                "autorizado": autorizado,

                "sesion": sesion,

                "pir": movimiento_pir,

                "mano": mano_agarrada,

                "alarma": alarma,

                "servos_activos": servos_activos,

                "duty_x": servo_x.duty_u16(),

                "duty_y": servo_y.duty_u16(),

                "frecuencia_x": servo_x.freq(),

                "frecuencia_y": servo_y.freq()

            }

            print(
                "TC_DATA," + json.dumps(datos)
            )

            ultima_impresion = ahora

        sleep_ms(1)

finally:

    detener_servos()

    sonido(0)

    servo_x.deinit()
    servo_y.deinit()
    buzzer.deinit()

    color(1, 0)