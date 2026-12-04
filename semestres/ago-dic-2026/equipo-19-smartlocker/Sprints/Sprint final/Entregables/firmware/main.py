# ============================================
# Proyecto: SmartLocker
# Archivo: main.py
# Objetivo: Coordinar sensores, teclado, alarmas y control del locker por MQTT.
# Equipo: Mora Vazquez Christian Omar (23241074); Muñoz Vázquez Cesar Adrián (23240346); Martínez Barcenas Carlos Enrique (23240394).
# Materia: Sistemas Programables - ISC TecNM León
# Semestre: ago-dic-2026
# ============================================
# ============================================================
# main
# Ingresa el PIN y pulsa # para abrir | D cierra | * borra | A = modo rostro
# LDR: CERRADO+luz = alarma (se apaga sin luz o al abrir)
#      ABIERTO+5s oscuro = cerrar
# DHT 10 s | Ultrasonico 15 s
# ============================================================

from time import sleep, ticks_ms, ticks_diff
import configuracion
from actuadores import Actuadores
from sensores import Sensores
from mqtt_cliente import MqttCliente

estado = "CERRADO"
entrada = ""
act = Actuadores()
sens = Sensores()
mqtt = None

modo_rostro = False
inicio_rostro = 0
ultimo_sensores = 0
ultimo_dht = 0
alarma_luz_activa = False
inicio_oscuro = 0


def abrir():
    global estado, entrada, modo_rostro, alarma_luz_activa, inicio_oscuro
    estado = "ABIERTO"
    entrada = ""
    modo_rostro = False
    alarma_luz_activa = False
    inicio_oscuro = 0
    act.alarma_luz_fin()
    act.beep(100, 2)
    act.solenoide_pulso()
    print("ESTADO: ABIERTO")
    if mqtt:
        mqtt.publicar(configuracion.TOPIC_ESTADO, estado, retain=True)
        mqtt.publicar(configuracion.TOPIC_FOTO, "1")
        mqtt.publicar(configuracion.TOPIC_ROSTRO, "0")
        mqtt.publicar(configuracion.TOPIC_ALARMA, "0", retain=True)


def cerrar():
    global estado, entrada, modo_rostro, inicio_oscuro
    estado = "CERRADO"
    entrada = ""
    modo_rostro = False
    inicio_oscuro = 0
    act.beep(60, 1)
    print("ESTADO: CERRADO")
    if mqtt:
        mqtt.publicar(configuracion.TOPIC_ESTADO, estado, retain=True)
        mqtt.publicar(configuracion.TOPIC_ROSTRO, "0")


def on_cmd(msg):
    if msg == "1":
        abrir()
    elif msg == "0":
        cerrar()


def activar_modo_rostro():
    global modo_rostro, inicio_rostro, entrada
    entrada = ""
    print("Modo rostro: preparate...")
    act.beep(120, 2)
    sleep(configuracion.ESPERA_FOTO_MS / 1000)
    modo_rostro = True
    inicio_rostro = ticks_ms()
    if mqtt:
        mqtt.publicar(configuracion.TOPIC_ROSTRO, "1")
    print("Modo rostro ACTIVADO")


def cancelar_modo_rostro(motivo="timeout"):
    global modo_rostro
    if not modo_rostro:
        return
    modo_rostro = False
    if mqtt:
        mqtt.publicar(configuracion.TOPIC_ROSTRO, "0")
    print("Modo rostro cancelado:", motivo)
    act.beep(80, 1)


def procesar_tecla(k):
    global entrada
    if k is None:
        return
    print("Tecla:", k)

    if k == "A":
        activar_modo_rostro()
        return
    if k == "D":
        cerrar()
        return
    if k == "*":
        entrada = ""
        print("PIN borrado")
    elif k == "#":
        print("PIN:", entrada)
        if entrada == configuracion.PIN_CORRECTO:
            abrir()
        else:
            act.alarma()
            print("PIN incorrecto")
            entrada = ""
    elif k in "0123456789" and len(entrada) < 6:
        entrada += k
        print("*" * len(entrada))


def publicar_dht():
    sens.leer_dht()
    print("T:{}C H:{}%".format(sens.temp, sens.hum))
    if mqtt:
        mqtt.publicar(configuracion.TOPIC_TEMP, "{} C".format(sens.temp))
        mqtt.publicar(configuracion.TOPIC_HUM, "{} %".format(sens.hum))


def publicar_ultrasonico():
    sens.leer_distancia()
    print(
        "D:{:.1f}cm | {}".format(
            sens.dist,
            "Hay paquete" if sens.ocupado else "No hay paquete",
        )
    )
    if mqtt:
        if sens.dist >= 0:
            mqtt.publicar(configuracion.TOPIC_DIST, "{:.1f} cm".format(sens.dist))
        else:
            mqtt.publicar(configuracion.TOPIC_DIST, "--")
        mqtt.publicar(configuracion.TOPIC_OCUPADO, "1" if sens.ocupado else "0")


def revisar_alarma_luz():
    global alarma_luz_activa, inicio_oscuro
    sens.leer_ldr()

    # Alarma solo CERRADOy si hayluz
    # Se apaga si ya no hay luz
    if estado == "CERRADO" and sens.hay_luz:
        if not alarma_luz_activa:
            print("ALERTA: luz con puerta CERRADA")
            alarma_luz_activa = True
            act.alarma_luz_inicio()
            if mqtt:
                mqtt.publicar(configuracion.TOPIC_ALARMA, "1", retain=True)
        else:
            act.alarma_luz_tick()
    else:
        if alarma_luz_activa:
            print("Alarma luz OFF")
            alarma_luz_activa = False
            act.alarma_luz_fin()
            if mqtt:
                mqtt.publicar(configuracion.TOPIC_ALARMA, "0", retain=True)

    # Auto_cierre ABIERTO mas 5 sin luz
    if estado == "ABIERTO":
        if not sens.hay_luz:
            if inicio_oscuro == 0:
                inicio_oscuro = ticks_ms()
            elif ticks_diff(ticks_ms(), inicio_oscuro) >= configuracion.TIEMPO_OSCURO_CERRAR_MS:
                print("LDR: 5 s oscuro → cerrando sistema")
                inicio_oscuro = 0
                cerrar()
        else:
            inicio_oscuro = 0
    else:
        inicio_oscuro = 0


def main():
    global mqtt, ultimo_sensores, ultimo_dht
    print("Iniciando SmartLocker...")
    print("ESTADO:", estado)

    mqtt = MqttCliente(callback_cmd=on_cmd)
    try:
        mqtt.conectar()
        mqtt.publicar(configuracion.TOPIC_ESTADO, estado, retain=True)
        mqtt.publicar(configuracion.TOPIC_ROSTRO, "0")
        mqtt.publicar(configuracion.TOPIC_ALARMA, "0", retain=True)
    except Exception as e:
        print("MQTT al inicio:", e)

    print("Ingresa el PIN y pulsa # para abrir | D cierra | A = rostro | * borra")
    ultimo_sensores = ticks_ms()
    ultimo_dht = ticks_ms()

    while True:
        k = act.leer_teclado()
        if k:
            procesar_tecla(k)

        revisar_alarma_luz()

        if modo_rostro and ticks_diff(ticks_ms(), inicio_rostro) > configuracion.TIMEOUT_ROSTRO_MS:
            cancelar_modo_rostro("timeout")

        if mqtt:
            mqtt.check()

        if ticks_diff(ticks_ms(), ultimo_dht) >= configuracion.INTERVALO_DHT_MS:
            publicar_dht()
            ultimo_dht = ticks_ms()

        if ticks_diff(ticks_ms(), ultimo_sensores) >= configuracion.INTERVALO_SENSORES_MS:
            publicar_ultrasonico()
            ultimo_sensores = ticks_ms()

        sleep(0.05)


main()