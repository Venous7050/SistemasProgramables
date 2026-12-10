# ============================================
# Proyecto:  Cuchara estabilizadora
# Archivo:   esp32_control.py
# Objetivo:  Recibir datos del MPU y controlar servos, sensores, LED RGB y buzzer.
# Equipo:    Jorge Juan Antonio Flores Rodríguez (23241113)
#            Brandon Imanol Ramírez López (23241111)
# Materia:   Sistemas Programables — ISC TecNM León
# Semestre:  ago-dic-2026
# ============================================

from machine import Pin, PWM, UART, time_pulse_us
from time import sleep_ms, sleep_us, ticks_ms, ticks_diff

# ==========================================
# COMUNICACION ENTRE LAS ESP32
# ==========================================

uart = UART(2, baudrate=115200, rx=16, tx=17, timeout=0)

# ==========================================
# SERVOMOTORES
# ==========================================

servo_x = PWM(Pin(14), freq=50, duty_u16=0)
servo_y = PWM(Pin(13), freq=50, duty_u16=0)

CENTRO_X = 90
CENTRO_Y = 90

SIGNO_X = -1
SIGNO_Y = 1

GANANCIA_X = 1.0
GANANCIA_Y = 1.0

MIN_X = 0
MAX_X = 180

MIN_Y = 0
MAX_Y = 180

# Mayor velocidad de correccion

PASO_X = 6
PASO_Y = 8

ZONA_MUERTA = 1.0

TIEMPO_CORRECCION = 10

INTERCAMBIAR_EJES = True

# ==========================================
# SENSOR ULTRASONICO
# ==========================================

trig = Pin(27, Pin.OUT)
echo = Pin(26, Pin.IN)

trig.value(0)

DISTANCIA_AGARRE = 7
DISTANCIA_ALERTA = 10

TIEMPO_ULTRASONICO = 65

# ==========================================
# SENSOR PIR
# ==========================================

pir = Pin(25, Pin.IN)

TIEMPO_REPOSO = 15000
TIEMPO_PIR = 60000

# ==========================================
# BUZZER
# ==========================================

buzzer = PWM(Pin(23), freq=2000, duty_u16=0)

# ==========================================
# LED RGB
# ==========================================

rojo = Pin(18, Pin.OUT)
verde = Pin(19, Pin.OUT)
azul = Pin(21, Pin.OUT)

ANODO_COMUN = False

def color(r, g, b):

    if ANODO_COMUN:

        rojo.value(1-r)
        verde.value(1-g)
        azul.value(1-b)

    else:

        rojo.value(r)
        verde.value(g)
        azul.value(b)

# ==========================================
# FUNCIONES DE LOS SERVOMOTORES
# ==========================================

def limitar(valor, minimo, maximo):

    return max(minimo, min(maximo, valor))


def mover_servo(servo, angulo):

    angulo = limitar(angulo, 0, 180)

    pulso = 1000 + (angulo / 180) * 1000

    duty = int(pulso * 65535 / 20000)

    servo.duty_u16(duty)


def movimiento_suave(actual, objetivo, paso):

    diferencia = objetivo - actual

    diferencia = limitar(
        diferencia, -paso, paso
    )

    return actual + diferencia

# ==========================================
# FUNCION DEL ULTRASONICO
# ==========================================

def medir_distancia():

    trig.value(0)
    sleep_us(2)

    trig.value(1)
    sleep_us(10)

    trig.value(0)

    try:

        tiempo = time_pulse_us(echo, 1, 6000)

        if tiempo <= 0:

            return -1

        distancia = tiempo * 0.0343 / 2

        return distancia

    except OSError:

        return -1

# ==========================================
# VARIABLES
# ==========================================

angulo_x = 0
angulo_y = 0

movimiento_mpu = 0

posicion_x = CENTRO_X
posicion_y = CENTRO_Y

objetivo_x = CENTRO_X
objetivo_y = CENTRO_Y

distancia = -1

mano_agarrada = False
uso_iniciado = False

datos_recibidos = False
servos_activos = False

lecturas_cerca = 0
lecturas_lejos = 0
lecturas_invalidas = 0

buffer = b""

estado = "ESPERA"

inicio = ticks_ms()

ultimo_dato = inicio
ultimo_movimiento = inicio

ultima_distancia = inicio
ultima_correccion = inicio
ultima_impresion = inicio

# ==========================================
# PRUEBA INICIAL DEL SISTEMA
# ==========================================

print("Cuchara estabilizadora")
print("Iniciando sistema...")

color(1, 0, 0)
sleep_ms(300)

color(0, 1, 0)
sleep_ms(300)

color(0, 0, 1)

buzzer.duty_u16(32768)

sleep_ms(200)

buzzer.duty_u16(0)

print("Esperando informacion del MPU6050")

# ==========================================
# CICLO PRINCIPAL
# ==========================================

try:

    while True:

        ahora = ticks_ms()

        # ==================================
        # RECIBIR DATOS DE ESP32 CAM
        # ==================================

        if uart.any():

            datos = uart.read()

            if datos:

                buffer += datos

                while b'\n' in buffer:

                    linea, buffer = buffer.split(b'\n', 1)

                    try:

                        partes = linea.decode().strip().split(",")

                        if partes[0] == "MPU" and len(partes) == 4:

                            x = float(partes[1])
                            y = float(partes[2])
                            mov = float(partes[3])

                            if (-180 <= x <= 180 and
                                -180 <= y <= 180 and
                                0 <= mov <= 500):

                                angulo_x = x
                                angulo_y = y

                                movimiento_mpu = mov

                                ultimo_dato = ticks_ms()

                                datos_recibidos = True

                        elif partes[0] == "ERROR_MPU":

                            datos_recibidos = False

                    except (ValueError, UnicodeError):

                        pass

                if len(buffer) > 256:

                    buffer = b""

        ahora = ticks_ms()

        comunicacion = (
            datos_recibidos and
            ticks_diff(ahora, ultimo_dato) < 500
        )

        # ==================================
        # CONTROL DE LOS SERVOMOTORES
        # ==================================

        if comunicacion:

            if estado != "REPOSO":

                if not servos_activos:

                    posicion_x = CENTRO_X
                    posicion_y = CENTRO_Y

                    mover_servo(servo_x, posicion_x)
                    mover_servo(servo_y, posicion_y)

                    servos_activos = True

                if ticks_diff(
                    ahora, ultima_correccion
                ) >= TIEMPO_CORRECCION:

                    # Seleccion de los ejes

                    if INTERCAMBIAR_EJES:

                        correccion_x = angulo_y
                        correccion_y = angulo_x

                    else:

                        correccion_x = angulo_x
                        correccion_y = angulo_y

                    # Evitar movimientos pequenos

                    if abs(correccion_x) < ZONA_MUERTA:

                        correccion_x = 0

                    if abs(correccion_y) < ZONA_MUERTA:

                        correccion_y = 0

                    # Calcular posiciones

                    objetivo_x = CENTRO_X + (
                        SIGNO_X *
                        correccion_x *
                        GANANCIA_X
                    )

                    objetivo_y = CENTRO_Y + (
                        SIGNO_Y *
                        correccion_y *
                        GANANCIA_Y
                    )

                    # Limitar recorrido

                    objetivo_x = limitar(
                        objetivo_x, MIN_X, MAX_X
                    )

                    objetivo_y = limitar(
                        objetivo_y, MIN_Y, MAX_Y
                    )

                    # Movimiento rapido y progresivo

                    posicion_x = movimiento_suave(
                        posicion_x,
                        objetivo_x,
                        PASO_X
                    )

                    posicion_y = movimiento_suave(
                        posicion_y,
                        objetivo_y,
                        PASO_Y
                    )

                    mover_servo(servo_x, posicion_x)
                    mover_servo(servo_y, posicion_y)

                    ultima_correccion = ahora

        else:

            # Detener servos si se pierde comunicacion

            servo_x.duty_u16(0)
            servo_y.duty_u16(0)

            servos_activos = False

        # ==================================
        # SENSOR PIR
        # ==================================

        pir_listo = (
            ticks_diff(ahora, inicio) >= TIEMPO_PIR
        )

        movimiento_pir = pir.value() if pir_listo else 0

        if movimiento_pir == 1:

            ultimo_movimiento = ahora

        if comunicacion and movimiento_mpu > 5:

            ultimo_movimiento = ahora

        # ==================================
        # SENSOR ULTRASONICO
        # ==================================

        if ticks_diff(
            ahora, ultima_distancia
        ) >= TIEMPO_ULTRASONICO:

            ultima_distancia = ahora

            nueva_distancia = medir_distancia()

            if nueva_distancia >= 2:

                distancia = nueva_distancia

                lecturas_invalidas = 0

                # Mano cerca

                if distancia <= DISTANCIA_AGARRE:

                    lecturas_cerca += 1
                    lecturas_lejos = 0

                    if lecturas_cerca >= 2:

                        mano_agarrada = True
                        uso_iniciado = True

                        ultimo_movimiento = ticks_ms()

                        lecturas_cerca = 2

                # Mano alejada

                elif distancia >= DISTANCIA_ALERTA:

                    lecturas_lejos += 1
                    lecturas_cerca = 0

                    if lecturas_lejos >= 2:

                        mano_agarrada = False

                        lecturas_lejos = 2

                else:

                    lecturas_cerca = 0
                    lecturas_lejos = 0

            else:

                lecturas_invalidas += 1

                lecturas_cerca = 0
                lecturas_lejos = 0

                if lecturas_invalidas >= 2:

                    distancia = -1

                    mano_agarrada = False

                    lecturas_invalidas = 2

        ahora = ticks_ms()

        # ==================================
        # ESTADOS DEL SISTEMA
        # ==================================

        if mano_agarrada and distancia >= 2:

            estado = "ACTIVO"

            ultimo_movimiento = ahora

        elif (pir_listo and
              comunicacion and
              movimiento_pir == 0 and
              distancia >= DISTANCIA_ALERTA and
              ticks_diff(ahora, ultimo_movimiento)
              >= TIEMPO_REPOSO):

            estado = "REPOSO"

            uso_iniciado = False

        elif uso_iniciado:

            estado = "ALERTA"

        elif distancia < 0:

            estado = "SIN LECTURA HC"

        else:

            estado = "ESPERA"

        # ==================================
        # CONTROL LED RGB Y BUZZER
        # ==================================

        if estado == "ACTIVO":

            color(0, 1, 0)

            buzzer.duty_u16(0)

        elif estado == "ALERTA":

            color(1, 0, 0)

            if ticks_diff(ahora, inicio) % 400 < 200:

                buzzer.duty_u16(32768)

            else:

                buzzer.duty_u16(0)

        elif estado == "REPOSO":

            color(0, 0, 1)

            buzzer.duty_u16(0)

        elif estado == "SIN LECTURA HC":

            color(1, 1, 0)

            buzzer.duty_u16(0)

        else:

            color(0, 0, 1)

            buzzer.duty_u16(0)

        # ==================================
        # MOSTRAR INFORMACION EN THONNY
        # ==================================

        if ticks_diff(ahora, ultima_impresion) >= 500:

            print("----------------------------")

            print("Estado:", estado)

            print("Comunicacion:", comunicacion)

            print("MPU X:", round(angulo_x, 2))
            print("MPU Y:", round(angulo_y, 2))

            print("Objetivo X:", round(objetivo_x, 2))
            print("Objetivo Y:", round(objetivo_y, 2))

            print("Servo X:", round(posicion_x, 2))
            print("Servo Y:", round(posicion_y, 2))

            if distancia >= 2:

                print("Distancia:", round(distancia, 2), "cm")

            else:

                print("Distancia: SIN ECO O FUERA DE RANGO")

            print("Mano detectada:", mano_agarrada)

            print("Movimiento MPU:", round(movimiento_mpu, 2))

            if pir_listo:

                print("PIR:", movimiento_pir)

            else:

                print("PIR: Estabilizando")

            ultima_impresion = ahora

        sleep_ms(1)

finally:

    buzzer.duty_u16(0)

    servo_x.deinit()
    servo_y.deinit()
    buzzer.deinit()

    color(0, 0, 0)

    print("Sistema detenido")
