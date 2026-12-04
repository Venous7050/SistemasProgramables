# PROYECTO: MotoSOS
# MATERIA: Sistemas Programables
# INTEGRANTES:
# Alan Mauricio Martínez Coronado — 23240005
# Emmanuel Alejandro García Silva — 23240007
# Cristobal Guerrero Fernandez — 23240014
# OBJETIVO: Implementar diagnostico control en Servidor\servidor.
"""Observador MQTT de solo lectura: python -m servidor.diagnostico_control."""
import argparse
import json
import time
import uuid

import paho.mqtt.client as mqtt

from servidor.configuracion import MQTT_BROKER, MQTT_PORT, MQTT_KEEPALIVE
from servidor.firebase_commands import TOPICOS


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--segundos', type=int, default=60)
    args = parser.parse_args()
    client = mqtt.Client(mqtt.CallbackAPIVersion.VERSION2, client_id='motosos_diagnostico_' + uuid.uuid4().hex[:8])

    def conectado(cli, userdata, flags, reason_code, properties):
        if not reason_code.is_failure:
            topics = list(TOPICOS.values()) + [
                'motosos/actuadores/estado',
                'motosos/dispositivo/estado',
            ]
            cli.subscribe([(topic, 1) for topic in topics])
            print('[DIAGNOSTICO] Suscrito a comandos y ACK del casco. No publica órdenes.', flush=True)

    def recibido(cli, userdata, message):
        print(json.dumps({'topico': message.topic, 'valor': message.payload.decode('utf-8', errors='replace'), 'retain': message.retain, 'timestamp': int(time.time() * 1000)}), flush=True)

    client.on_connect, client.on_message = conectado, recibido
    client.connect(MQTT_BROKER, MQTT_PORT, MQTT_KEEPALIVE)
    client.loop_start()
    try:
        time.sleep(max(1, min(args.segundos, 600)))
    except KeyboardInterrupt:
        pass
    finally:
        client.disconnect()
        client.loop_stop()


if __name__ == '__main__':
    main()
