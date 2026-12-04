# PROYECTO: MotoSOS
# MATERIA: Sistemas Programables
# INTEGRANTES:
# Alan Mauricio Martínez Coronado — 23240005
# Emmanuel Alejandro García Silva — 23240007
# Cristobal Guerrero Fernandez — 23240014
# OBJETIVO: Implementar diagnostico telemetria en Servidor\servidor.
"""Diagnostico temporal de solo lectura: MQTT y rutas RTDB, sin comandos."""
import argparse
from collections import Counter
import json
import time
import uuid

import firebase_admin
from firebase_admin import credentials, db
import paho.mqtt.client as mqtt

from servidor.configuracion import CREDENTIALS, DATABASE_URL, MQTT_BROKER, MQTT_PORT
from servidor.mqtt_bridge import TOPICOS


def resumen(value):
    """No registrar coordenadas, perfiles, tokens ni texto arbitrario."""
    allowed = (
        'ultima_actualizacion', 'dispositivo_ultima_confirmacion',
        'dispositivo_estado', 'firmware_version', 'fuerza_g', 'temperatura',
        'bpm', 'estado_emergencia', 'estado', 'ultimo_latido', 'version',
    )
    return {k: value[k] for k in allowed if k in value} if isinstance(value, dict) else None


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--segundos', type=int, default=30)
    args = parser.parse_args()
    app = firebase_admin.initialize_app(credentials.Certificate(str(CREDENTIALS)), {
        'databaseURL': DATABASE_URL, 'httpTimeout': 12,
    }, name='diagnostico_' + uuid.uuid4().hex[:8])
    result = {
        'broker': MQTT_BROKER, 'puerto': MQTT_PORT,
        'database': DATABASE_URL, 'inicio_ms': int(time.time() * 1000),
        'mqtt_conectado': False, 'suscripcion_confirmada': False,
    }
    paths = ['telemetria_actual', 'vistas/telemetria', 'configuracion/telemetry_bridge']

    def read():
        snapshots = {}
        for path in paths:
            try:
                snapshots['moto_sos/' + path] = resumen(db.reference('moto_sos/' + path, app=app).get())
            except Exception as exc:
                snapshots['moto_sos/' + path] = {'error': type(exc).__name__}
        return snapshots

    counts, retained, samples = Counter(), Counter(), {}
    result['antes'] = read()
    client = mqtt.Client(mqtt.CallbackAPIVersion.VERSION2,
                         client_id='motosos_diag_' + uuid.uuid4().hex[:10])

    def connect(cli, userdata, flags, reason, properties):
        result['mqtt_conectado'] = not reason.is_failure
        if not reason.is_failure:
            cli.subscribe([(topic, 0) for topic in TOPICOS])

    def subscribed(cli, userdata, mid, reasons, properties):
        result['suscripcion_confirmada'] = bool(reasons) and all(not reason.is_failure for reason in reasons)

    def receive(cli, userdata, message):
        if message.retain:
            retained[message.topic] += 1
            return
        counts[message.topic] += 1
        if message.topic not in samples:
            sample = {'recibido_ms': int(time.time() * 1000), 'bytes': len(message.payload)}
            try:
                text = message.payload.decode('utf8')
                if message.topic in ('motosos/aceleracion', 'motosos/temperatura', 'motosos/pulso'):
                    value = float(text)
                    if value == value and abs(value) != float('inf'):
                        sample['valor'] = value
                elif message.topic == 'motosos/dispositivo/estado':
                    sample['valor'] = resumen(json.loads(text))
            except (ValueError, UnicodeError):
                sample['formato_invalido'] = True
            samples[message.topic] = sample

    client.on_connect, client.on_subscribe, client.on_message = connect, subscribed, receive
    try:
        client.connect(MQTT_BROKER, MQTT_PORT, 30)
        client.loop_start()
        time.sleep(max(1, min(args.segundos, 600)))
    except (OSError, ValueError) as exc:
        result['error_mqtt'] = type(exc).__name__
    except KeyboardInterrupt:
        result['interrumpido'] = True
    finally:
        client.disconnect()
        client.loop_stop()
        result.update(mensajes_en_vivo=dict(counts), retenidos_ignorados=dict(retained),
                      primeras_muestras=samples, despues=read(), fin_ms=int(time.time() * 1000))
        firebase_admin.delete_app(app)
    print(json.dumps(result, ensure_ascii=True, indent=2))
    return 0 if counts else 2


if __name__ == '__main__':
    raise SystemExit(main())
