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
# Archivo: servidor/simulador_actuadores.py

"""Simulador pasivo MQTT NAUTILUS. Nunca controla motores físicos.

No usar en broker abierto a internet. No se suscribe a los tópicos de firmware.
"""
import argparse
import json
import time
from nautilus_server.application.adapters.vision.mqtt_simulado import (
    ActuadoresVirtuales, TOPIC_INTENCION, TOPIC_ESTADO,
    construir_cliente, traducir_accion, validar_intencion,
)


def main():
    ap = argparse.ArgumentParser(description='NAUTILUS: simulador virtual de actuadores por MQTT')
    ap.add_argument('--host', default='127.0.0.1')
    ap.add_argument('--port', type=int, default=1883)
    args = ap.parse_args()
    estado = {'act': ActuadoresVirtuales(), 'ultima': 0.0, 'seq': 0}
    client = construir_cliente('nautilus-actuadores-SIM')

    def publicar(motivo):
        payload = {**estado['act'].json(), 'motivo': motivo,
                   'timestamp_ms': int(time.time() * 1000)}
        client.publish(TOPIC_ESTADO, json.dumps(payload, ensure_ascii=False), qos=0, retain=False)
        print('VIRTUAL:', estado['act'].accion, 'MI=', estado['act'].motor_izquierdo,
              'MD=', estado['act'].motor_derecho, 'servo=', estado['act'].servo_abierto,
              'bomba=', estado['act'].bomba_encendida, '|', motivo, flush=True)

    def conectado(cli, userdata, flags, reason_code, properties):
        if reason_code == 0:
            print('Conectado al broker. Escuchando SOLO:', TOPIC_INTENCION, flush=True)
            cli.subscribe(TOPIC_INTENCION, qos=0)
            publicar('inicio_seguro')
        else:
            print('Error MQTT:', reason_code, flush=True)

    def recibido(cli, userdata, message):
        try:
            datos = json.loads(message.payload.decode('utf-8'))
            accion = validar_intencion(datos)
            if datos['seq'] <= estado['seq']:
                return
            estado['seq'] = datos['seq']
            estado['act'] = traducir_accion(accion)
            estado['ultima'] = time.monotonic()
            publicar('comando_virtual')
        except (ValueError, UnicodeDecodeError, json.JSONDecodeError) as exc:
            estado['act'] = ActuadoresVirtuales()
            estado['ultima'] = 0.0
            publicar('mensaje_rechazado: ' + str(exc))

    client.on_connect = conectado
    client.on_message = recibido
    client.connect(args.host, args.port, keepalive=15)
    client.loop_start()
    print('SIMULACIÓN EXCLUSIVA; no se envía nada a motores reales. Ctrl+C para salir.')
    try:
        while True:
            if estado['ultima'] and time.monotonic() - estado['ultima'] > 1.5:
                estado['act'] = ActuadoresVirtuales()
                estado['ultima'] = 0.0
                publicar('watchdog: sin nuevas intenciones')
            time.sleep(0.1)
    except KeyboardInterrupt:
        pass
    finally:
        estado['act'] = ActuadoresVirtuales()
        publicar('salida')
        client.loop_stop()
        client.disconnect()

if __name__ == '__main__':
    main()
