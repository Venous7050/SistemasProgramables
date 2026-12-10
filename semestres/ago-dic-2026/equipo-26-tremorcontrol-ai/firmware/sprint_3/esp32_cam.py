# ============================================
# Proyecto: Cuchara estabilizadora (Equipo 26)
# Archivo: esp32_cam.py
# Objetivo: Lectura MPU6050 y captura JPEG por Wi-Fi
# Equipo: Jorge Juan Antonio Flores Rodríguez (23241113)
#         Brandon Imanol Ramírez López (23241111)
# Materia: Sistemas Programables — ISC TecNM León
# Semestre: ago-dic-2026
# ============================================

# ======================================================
# Cuchara estabilizadora - ESP32 CAM
# MPU6050 + CAMARA WIFI
# ======================================================

from machine import Pin, SoftI2C
from time import sleep_ms, ticks_ms, ticks_diff
from math import atan2, sqrt, pi
from struct import unpack

import network
import socket
import gc

# ======================================================
# CONFIGURACION WIFI
# ======================================================

SSID = 'NOMBRE_DE_TU_WIFI'
PASSWORD = 'CONTRASENA_DE_TU_WIFI'

TOKEN = 'TU_TOKEN_DE_CAMARA'

PUERTO = 8080

# ======================================================
# CONFIGURACION MPU6050
# ======================================================

MPU = 0x68

FILTRO = 0.85

TIEMPO_LECTURA = 5

i2c = None

referencia_x = 0
referencia_y = 0

filtro_x = 0
filtro_y = 0

ultimo_mpu = ticks_ms()
ultimo_reintento = ticks_ms()

# ======================================================
# CONFIGURACION CAMARA
# ======================================================

ANCHO = 320
ALTO = 240

CALIDAD_JPEG = 60

cam = None
encoder = None

ultimo_frame = ticks_ms()

TIEMPO_CERRAR_CAMARA = 3000

# ======================================================
# INICIAR MPU6050
# ======================================================

def iniciar_mpu():

    sensor = SoftI2C(
        sda=Pin(13),
        scl=Pin(14),
        freq=100000
    )

    if MPU not in sensor.scan():

        raise OSError("MPU6050 no detectado")

    sensor.writeto_mem(MPU, 0x6B, b'\x00')

    sensor.writeto_mem(MPU, 0x1C, b'\x00')

    sensor.writeto_mem(MPU, 0x1B, b'\x00')

    sensor.writeto_mem(MPU, 0x1A, b'\x03')

    sleep_ms(100)

    return sensor

# ======================================================
# LEER MPU
# ======================================================

def leer_mpu():

    datos = i2c.readfrom_mem(
        MPU,
        0x3B,
        14
    )

    ax, ay, az, temp, gx, gy, gz = unpack(
        ">7h",
        datos
    )

    x = atan2(
        ay,
        sqrt(ax**2 + az**2)
    ) * 180 / pi

    y = atan2(
        -ax,
        sqrt(ay**2 + az**2)
    ) * 180 / pi

    movimiento = sqrt(
        gx**2 + gy**2 + gz**2
    ) / 131

    return x, y, movimiento

# ======================================================
# CALIBRAR MPU
# ======================================================

def calibrar():

    global i2c
    global referencia_x
    global referencia_y

    while True:

        try:

            i2c = iniciar_mpu()

            print("MPU6050 detectado")

            print("MANTENER MANGO QUIETO Y NIVELADO")

            sleep_ms(3000)

            suma_x = 0
            suma_y = 0

            for _ in range(100):

                x, y, movimiento = leer_mpu()

                suma_x += x
                suma_y += y

                sleep_ms(10)

            referencia_x = suma_x / 100
            referencia_y = suma_y / 100

            print("REFERENCIA X:", referencia_x)
            print("REFERENCIA Y:", referencia_y)

            print("Calibracion terminada")

            return

        except OSError as error:

            print("ERROR_MPU", error, sep=",")

            sleep_ms(500)

# ======================================================
# TRANSMITIR MPU A ESP32 NORMAL
# ======================================================

def transmitir_mpu(forzar=False):

    global i2c

    global filtro_x
    global filtro_y

    global ultimo_mpu
    global ultimo_reintento

    ahora = ticks_ms()

    if not forzar and ticks_diff(
        ahora,
        ultimo_mpu
    ) < TIEMPO_LECTURA:

        return

    ultimo_mpu = ahora

    try:

        if i2c is None:

            if not forzar and ticks_diff(
                ahora,
                ultimo_reintento
            ) < 200:

                return

            ultimo_reintento = ahora

            i2c = iniciar_mpu()

        x, y, movimiento = leer_mpu()

        x -= referencia_x
        y -= referencia_y

        filtro_x = (
            filtro_x * (1 - FILTRO)
            + x * FILTRO
        )

        filtro_y = (
            filtro_y * (1 - FILTRO)
            + y * FILTRO
        )

        print(
            "MPU,{:.2f},{:.2f},{:.2f}".format(
                filtro_x,
                filtro_y,
                movimiento
            )
        )

    except OSError as error:

        i2c = None

        ultimo_reintento = ticks_ms()

        print("ERROR_MPU", error, sep=",")

# ======================================================
# ABRIR CAMARA
# ======================================================

def abrir_camara():

    global cam
    global encoder
    global ultimo_frame

    if cam is not None:

        return

    from camera import Camera, PixelFormat, FrameSize

    import jpeg

    gc.collect()

    print("INICIANDO_CAMARA_RGB565")

    try:

        cam = Camera(

            data_pins=[
                4, 5, 18, 19,
                36, 39, 34, 35
            ],

            vsync_pin=25,
            href_pin=23,

            sda_pin=26,
            scl_pin=27,

            pclk_pin=22,

            xclk_pin=21,

            xclk_freq=10000000,

            powerdown_pin=-1,
            reset_pin=-1,

            pixel_format=PixelFormat.RGB565,

            frame_size=FrameSize.QVGA,

            fb_count=1,

            init=False
        )

        cam.init()

        sleep_ms(100)

        cam.capture()

        cam.free_buffer()

        encoder = jpeg.Encoder(

            width=ANCHO,

            height=ALTO,

            pixel_format="RGB565_BE",

            quality=CALIDAD_JPEG,

            rotation=0
        )

        ultimo_frame = ticks_ms()

        print("CAMARA_LISTA")

    except Exception:

        cerrar_camara()

        raise

# ======================================================
# CERRAR CAMARA
# ======================================================

def cerrar_camara():

    global cam
    global encoder
    global i2c

    estaba_abierta = cam is not None

    if estaba_abierta:

        try:

            cam.deinit()

        except Exception as error:

            print("CAM_CLOSE_ERROR", error)

    cam = None
    encoder = None

    if estaba_abierta:

        i2c = None

        gc.collect()

        transmitir_mpu(True)

        print("CAMARA_CERRADA")

        print("MPU_PRIORITARIO")

# ======================================================
# CAPTURAR IMAGEN
# ======================================================

def fotografia():

    global ultimo_frame

    abrir_camara()

    try:

        datos = bytes(cam.capture())

    finally:

        cam.free_buffer()

    if len(datos) != ANCHO * ALTO * 2:

        raise ValueError("Imagen RGB incompleta")

    imagen = bytes(
        encoder.encode(datos)
    )

    del datos

    if not imagen.startswith(b"\xff\xd8"):

        raise ValueError("JPEG incorrecto")

    final = imagen.rfind(b"\xff\xd9")

    if final < 2:

        raise ValueError("JPEG incompleto")

    imagen = imagen[:final + 2]

    ultimo_frame = ticks_ms()

    transmitir_mpu(True)

    return imagen

# ======================================================
# ENVIO HTTP
# ======================================================

def enviar_bytes(cliente, datos):

    enviados = 0

    inicio_envio = ticks_ms()

    while enviados < len(datos):

        if ticks_diff(
            ticks_ms(),
            inicio_envio
        ) > 12000:

            raise OSError("Envio agotado")

        final = min(
            enviados + 1024,
            len(datos)
        )

        cantidad = cliente.send(
            datos[enviados:final]
        )

        if not cantidad:

            raise OSError("Conexion interrumpida")

        enviados += cantidad

        transmitir_mpu()

# ======================================================
# RESPUESTA HTTP
# ======================================================

def responder(
    cliente,
    estado,
    contenido,
    tipo="text/plain"
):

    encabezado = (
        "HTTP/1.1 " + estado + "\r\n"
        "Content-Type: " + tipo + "\r\n"
        "Content-Length: "
        + str(len(contenido)) + "\r\n"
        "Cache-Control: no-store\r\n"
        "Connection: close\r\n"
        "\r\n"
    ).encode()

    enviar_bytes(cliente, encabezado)

    enviar_bytes(cliente, contenido)

# ======================================================
# ATENDER SOLICITUDES
# ======================================================

def atender(cliente):

    global ultimo_frame

    iniciada = False

    try:

        cliente.settimeout(1)

        peticion = b""

        while b"\r\n\r\n" not in peticion:

            datos = cliente.recv(512)

            if not datos:

                return

            peticion += datos

            transmitir_mpu()

            if len(peticion) > 2048:

                return

        lineas = peticion.decode().split("\r\n")

        partes = lineas[0].split()

        if len(partes) < 2:

            return

        ruta = partes[1]

        permitido = False

        for linea in lineas[1:]:

            if linea.lower().startswith("x-tc-camera:"):

                permitido = (
                    linea.split(":", 1)[1].strip()
                    == TOKEN
                )

                break

        if not permitido:

            responder(
                cliente,
                "403 Forbidden",
                b"Acceso denegado"
            )

            return

        if ruta == "/frame":

            imagen = fotografia()

            iniciada = True

            cliente.settimeout(3)

            responder(
                cliente,
                "200 OK",
                imagen,
                "image/jpeg"
            )

            ultimo_frame = ticks_ms()

            del imagen

        elif ruta == "/close":

            cerrar_camara()

            iniciada = True

            responder(
                cliente,
                "200 OK",
                b"Camara cerrada"
            )

        elif ruta == "/status":

            responder(
                cliente,
                "200 OK",
                b'{"servidor":true}',
                "application/json"
            )

        else:

            responder(
                cliente,
                "404 Not Found",
                b"No encontrado"
            )

    except Exception as error:

        print("CAM_ERROR", repr(error))

        cerrar_camara()

        if not iniciada:

            try:

                responder(
                    cliente,
                    "500 Internal Server Error",
                    str(error).encode()
                )

            except Exception:

                pass

    finally:

        cliente.close()

        transmitir_mpu(True)

# ======================================================
# INICIAR SISTEMA
# ======================================================

print("==============================")
print("Cuchara estabilizadora")
print("ESP32 CAM + MPU6050")
print("==============================")

calibrar()

wifi = network.WLAN(network.STA_IF)

wifi.active(True)

try:

    if not wifi.isconnected():

        wifi.connect(SSID, PASSWORD)

except Exception as error:

    print("WIFI_ERROR", error)

ultimo_wifi = ticks_ms()

servidor = None

# ======================================================
# CICLO PRINCIPAL
# ======================================================

try:

    while True:

        transmitir_mpu()

        ahora = ticks_ms()

        if wifi.isconnected():

            if servidor is None:

                try:

                    servidor = socket.socket()

                    servidor.setsockopt(
                        socket.SOL_SOCKET,
                        socket.SO_REUSEADDR,
                        1
                    )

                    servidor.bind(
                        ("0.0.0.0", PUERTO)
                    )

                    servidor.listen(1)

                    servidor.setblocking(False)

                    print(
                        "CAM_IP",
                        wifi.ifconfig()[0],
                        sep=","
                    )

                    print("SERVIDOR_CAMARA_ACTIVO")

                except OSError as error:

                    print("WIFI_ERROR", error)

                    if servidor is not None:

                        servidor.close()

                    servidor = None

            if servidor is not None:

                try:

                    cliente, direccion = servidor.accept()

                except OSError:

                    cliente = None

                if cliente is not None:

                    atender(cliente)

        else:

            if servidor is not None:

                servidor.close()

                servidor = None

                cerrar_camara()

            if ticks_diff(
                ahora,
                ultimo_wifi
            ) >= 15000:

                ultimo_wifi = ahora

                try:

                    wifi.disconnect()

                    wifi.connect(
                        SSID,
                        PASSWORD
                    )

                except Exception as error:

                    print("WIFI_ERROR", error)

        if cam is not None:

            if ticks_diff(
                ticks_ms(),
                ultimo_frame
            ) >= TIEMPO_CERRAR_CAMARA:

                cerrar_camara()

        sleep_ms(TIEMPO_LECTURA)

finally:

    cerrar_camara()

    if servidor is not None:

        servidor.close()