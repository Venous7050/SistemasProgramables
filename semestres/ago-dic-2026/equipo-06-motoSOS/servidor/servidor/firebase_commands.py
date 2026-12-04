# PROYECTO: MotoSOS
# MATERIA: Sistemas Programables
# INTEGRANTES:
# Alan Mauricio Martínez Coronado — 23240005
# Emmanuel Alejandro García Silva — 23240007
# Cristobal Guerrero Fernandez — 23240014
# OBJETIVO: Convertir comandos Firebase en órdenes MQTT para los actuadores.
import json
import os
import threading
import time
import uuid

import firebase_admin
import paho.mqtt.client as mqtt
from firebase_admin import credentials, db
from servidor.command_requests import ProcesadorSolicitudes

from servidor.configuracion import (
    CREDENTIALS,
    DATABASE_URL,
    MQTT_BROKER,
    MQTT_KEEPALIVE,
    MQTT_PORT,
)

# ======================================
# CONFIGURACION
# ======================================

TOPICOS = {
    "buzzer": "motosos/buzzer/cmd",
    "ventilador": "motosos/ventilador/cmd",
    "vibrador": "motosos/vibrador/cmd",
    "cancelar": "motosos/cancelar/cmd"
}

ESTADOS_INICIALES = {
    "buzzer": "OFF",
    "ventilador": "OFF",
    "vibrador": "OFF",
    "cancelar": "OFF"
}

ultimo_estado = {
    nombre: None for nombre in TOPICOS
}

mqtt_conectado = threading.Event()
bloqueo_comandos = threading.RLock()


# ======================================
# MQTT
# ======================================

def on_connect(client, userdata, flags, reason_code, properties):
    if reason_code.is_failure:
        print("Error MQTT:", reason_code)
        mqtt_conectado.clear()
        return

    mqtt_conectado.set()
    print("[MQTT] Conectado correctamente")


def on_disconnect(client, userdata, flags, reason_code, properties):
    mqtt_conectado.clear()
    print("[MQTT] Desconectado:", reason_code)


def publicar_comando(cliente, nombre, valor):
    if not mqtt_conectado.is_set():
        print("[MQTT] Sin conexion. Comando no enviado.")
        return False

    topico = TOPICOS[nombre]

    try:
        info = cliente.publish(
            topico,
            payload=valor,
            qos=1,
            retain=False
        )

        if info.rc != mqtt.MQTT_ERR_SUCCESS:
            print("[MQTT] Fallo al publicar:", nombre)
            return False

        info.wait_for_publish(timeout=3)

        if not info.is_published():
            print("[MQTT] Envio no confirmado:", nombre)
            return False

        print(f"[MQTT] {topico} -> {valor}")
        return True

    except Exception as error:
        print("[MQTT] Error:", error)
        return False


# ======================================
# FIREBASE -> MQTT
# ======================================

def crear_listener(cliente, referencia):
    inicializado = False

    def recibir_cambio(evento):
        nonlocal inicializado
        if evento.event_type not in ("put", "patch"):
            return

        if evento.path == "/":
            cambios = evento.data
            if not isinstance(cambios, dict):
                return

        else:
            nombre = evento.path.strip("/")
            if "/" in nombre:
                return

            cambios = {nombre: evento.data}

        for nombre, valor in cambios.items():
            if nombre not in TOPICOS:
                continue

            if valor not in ("ON", "OFF"):
                print("[FIREBASE] Valor invalido:", nombre, valor)
                continue

            # The initial snapshot is persisted intent, not a new action.
            if not inicializado and evento.path == "/":
                ultimo_estado[nombre] = valor
                continue

            # Cancelacion: comando de un solo uso
            if nombre == "cancelar":
                with bloqueo_comandos:
                    if valor == "ON" and ultimo_estado[nombre] != "ON":
                        if publicar_comando(cliente, nombre, "ON"):
                            referencia.child("cancelar").set("OFF")
                            print("[FIREBASE] Cancelar restablecido a OFF")
                    ultimo_estado[nombre] = valor
                continue

            # No reenviar comandos sin cambios
            with bloqueo_comandos:
                if ultimo_estado[nombre] == valor:
                    continue
                if publicar_comando(cliente, nombre, valor):
                    ultimo_estado[nombre] = valor
        inicializado = True

    return referencia.listen(recibir_cambio)


# ======================================
# INICIO
# ======================================

def main():
    from servidor.lifecycle import ServiceLifecycle
    lifecycle = ServiceLifecycle('firebase_commands')
    cred = credentials.Certificate(str(CREDENTIALS))

    firebase_admin.initialize_app(cred, {
        "databaseURL": DATABASE_URL, "httpTimeout": 12,
    })

    referencia = db.reference("moto_sos/comandos")

    cliente = mqtt.Client(
        callback_api_version=mqtt.CallbackAPIVersion.VERSION2,
        client_id=f"motosos_control_{uuid.uuid4().hex[:8]}"
    )

    cliente.on_connect = on_connect
    cliente.on_disconnect = on_disconnect

    escucha = None
    solicitudes = None
    raiz = db.reference("moto_sos")
    estado_puente = raiz.child("configuracion/control_bridge")
    procesador_ref = [None]

    def publicar_solicitud(nombre, valor):
        # Suppress the legacy listener's echo, including repeated ON/OFF intent.
        ultimo_estado[nombre] = valor
        ctx = procesador_ref[0].contexto_actual if procesador_ref[0] is not None else None
        if ctx is not None:
            try:
                solicitud_ctx = ctx.get("solicitud") or {}
                meta_payload = json.dumps({
                    "comando": nombre,
                    "valor": valor,
                    "request_id": ctx.get("request_id"),
                    "uid": ctx.get("uid"),
                    "timestamp": int(time.time() * 1000),
                    "expira_en": solicitud_ctx.get("expira_en"),
                })
                cliente.publish("motosos/comandos/meta", payload=meta_payload, qos=1, retain=False)
            except Exception as exc:
                print("[MQTT] No se pudo publicar metadatos de correlacion:", exc)
        publicado = publicar_comando(cliente, nombre, valor)
        if publicado:
            referencia.child(nombre).set("OFF" if nombre == "cancelar" else valor)
        return publicado

    try:
        cliente.connect(MQTT_BROKER, MQTT_PORT, MQTT_KEEPALIVE)
        cliente.loop_start()

        if not mqtt_conectado.wait(timeout=10):
            raise RuntimeError("No se pudo conectar a MQTT")

        # Requests are the primary input. Listening to their mirrored string
        # values in another process would publish twice. Legacy mode is opt-in.
        if os.getenv("MOTOSOS_LEGACY_COMMANDS", "0") == "1":
            escucha = crear_listener(cliente, referencia)
        procesador = ProcesadorSolicitudes(raiz, publicar_solicitud, TOPICOS, bloqueo=bloqueo_comandos)
        procesador_ref[0] = procesador
        solicitudes = raiz.child("solicitudes_comando").listen(
            lambda event: None if lifecycle.stop.is_set() else procesador.recibir(event))

        print("[FIREBASE] Escuchando comandos...")
        print("[SISTEMA] Control remoto Moto-SOS activo")

        while not lifecycle.stop.is_set():
            estado_puente.update({"estado": "CONECTADO" if mqtt_conectado.is_set() else "SIN_MQTT", "ultimo_latido": int(time.time() * 1000), "version": 2})
            thread = getattr(solicitudes, '_thread', None)
            listener_ok = thread is not None and thread.is_alive()
            lifecycle.report('CONECTADO' if mqtt_conectado.is_set() and listener_ok else 'ERROR_COMUNICACION',
                             mqtt=mqtt_conectado.is_set(), firebase=True, listener=listener_ok)
            lifecycle.stop.wait(5)

    except KeyboardInterrupt:
        print("\nDeteniendo control remoto...")

    finally:
        from servidor.lifecycle import close_listener
        closed = True
        if escucha is not None:
            closed = close_listener(escucha) and closed
        if solicitudes is not None:
            closed = close_listener(solicitudes) and closed
        try:
            estado_puente.update({"estado": "DETENIDO", "ultimo_latido": int(time.time() * 1000), "version": 2})
        except Exception:
            pass

        cliente.disconnect()
        cliente.loop_stop()
        lifecycle.report('DETENIDO', mqtt=False)
        if not closed:
            print('Listener SSE no cerro dentro del limite; conexiones liberadas al salir del proceso.', flush=True)
            import sys
            sys.stdout.flush()
            sys.stderr.flush()
            os._exit(0)


if __name__ == "__main__":
    main()
