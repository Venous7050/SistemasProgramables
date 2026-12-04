# PROYECTO: MotoSOS
# MATERIA: Sistemas Programables
# INTEGRANTES:
# Alan Mauricio Martínez Coronado — 23240005
# Emmanuel Alejandro García Silva — 23240007
# Cristobal Guerrero Fernandez — 23240014
# OBJETIVO: Transferir telemetría MQTT a Firebase y conservar el último fix GPS.
"""Puente Moto-SOS: MQTT -> Firebase + ultima ubicacion valida con timestamp.
Conserva los topics originales; agrega motosos/gps/estado si firmware GPS v2.
No guardar ubicacion falsa ni inventar posicion.
"""
import json
import math
import threading
import time
import uuid

import firebase_admin
import paho.mqtt.client as mqtt
from firebase_admin import credentials, db
from servidor.lifecycle import ServiceLifecycle

from servidor.configuracion import (
    CREDENTIALS,
    DATABASE_URL,
    MQTT_BROKER,
    MQTT_KEEPALIVE,
    MQTT_PORT,
)
TOPICOS = [
    'motosos/aceleracion', 'motosos/temperatura', 'motosos/pulso',
    'motosos/ubicacion', 'motosos/gps/estado',
    'motosos/alerta', 'motosos/emergencia/confirmada',
    'motosos/actuadores/estado',
    'motosos/dispositivo/estado',
    'motosos/comandos/meta',
]
pendientes = {}
ultimo_comando_meta = {}
ultimo_fix = None
estado_gps_v2 = None
bloqueo = threading.Lock()
mqtt_conectado = threading.Event()
suscripcion_confirmada = threading.Event()
evento_urgente = threading.Event()


def parsear_coords(mensaje):
    try:
        lat, lon = (float(x.strip()) for x in mensaje.split(','))
        if math.isfinite(lat) and math.isfinite(lon) and -90 <= lat <= 90 and -180 <= lon <= 180:
            return lat, lon
    except (ValueError, AttributeError, TypeError):
        pass
    return None


def _numero(valor, minimo=0, maximo=float('inf')):
    return (isinstance(valor, (int, float)) and not isinstance(valor, bool)
            and math.isfinite(valor) and minimo <= valor <= maximo)


def _constante_invalida(valor):
    raise ValueError('Constante JSON no finita')


def on_connect(client, userdata, flags, reason_code, properties):
    suscripcion_confirmada.clear()
    if reason_code.is_failure:
        print('Error MQTT:', reason_code)
        mqtt_conectado.clear()
        return
    mqtt_conectado.set()
    client.subscribe([(t, 0) for t in TOPICOS])
    print('MQTT conectado, telemetria y GPS v2 suscritos')


def on_disconnect(client, userdata, flags, reason_code, properties):
    mqtt_conectado.clear()
    suscripcion_confirmada.clear()
    print('MQTT desconectado:', reason_code)


def on_subscribe(client, userdata, mid, reason_codes, properties):
    if reason_codes and all(not code.is_failure for code in reason_codes):
        suscripcion_confirmada.set()


def on_message(client, userdata, msg):
    global ultimo_fix, estado_gps_v2
    try:
        # Los topics actuales son eventos en vivo; no renovar datos con snapshots retenidos.
        if getattr(msg, 'retain', False) or len(msg.payload) > 4096:
            return
        texto = msg.payload.decode('utf-8').strip()
        topico = msg.topic
        cambios = {}
        ahora_ms = int(time.time() * 1000)
        with bloqueo:
            if topico == 'motosos/dispositivo/estado':
                estado = json.loads(texto, parse_constant=_constante_invalida)
                if not isinstance(estado, dict) or estado.get('estado') != 'CONECTADO':
                    return
                version = estado.get('firmware_version')
                if not isinstance(version, str) or len(version) > 64:
                    return
                cambios.update(
                    dispositivo_estado='CONECTADO',
                    firmware_version=version,
                    dispositivo_ultima_confirmacion=ahora_ms,
                )
                actuadores_rep = estado.get('actuadores')
                if isinstance(actuadores_rep, dict):
                    mapa_act = pendientes.setdefault('_actuadores_estado', {})
                    for nombre_act in ('buzzer', 'vibrador', 'ventilador'):
                        info_act = actuadores_rep.get(nombre_act)
                        if not isinstance(info_act, dict):
                            continue
                        salida_gpio = info_act.get('salida_gpio')
                        if not isinstance(salida_gpio, bool):
                            continue
                        prev_act = mapa_act.get(nombre_act, {})
                        mapa_act[nombre_act] = {
                            **prev_act,
                            'actuador': nombre_act,
                            'valor': 'ON' if salida_gpio else 'OFF',
                            'estado': 'EJECUTADO',
                            'salida_gpio': salida_gpio,
                            'confirmacion': 'LECTURA_SALIDA_GPIO',
                            'modo': info_act.get('modo', prev_act.get('modo', 'TELEMETRIA')),
                            'actualizado': ahora_ms,
                            'confirmado_telemetria_en': ahora_ms,
                        }
                emergencia_rep = estado.get('emergencia')
                if isinstance(emergencia_rep, dict):
                    est_em = emergencia_rep.get('estado')
                    if est_em in (
                        'NORMAL', 'IMPACTO_DETECTADO', 'PREALERTA',
                        'CANCELADA', 'CONFIRMADA', 'NOTIFICADA',
                    ):
                        cambios['estado_emergencia'] = est_em
                        restante = emergencia_rep.get('tiempo_restante_ms')
                        if isinstance(restante, int) and not isinstance(restante, bool):
                            cambios['tiempo_restante_ms'] = max(0, restante)
                        inc_id = emergencia_rep.get('incidente_id')
                        if isinstance(inc_id, str) and len(inc_id) <= 64:
                            cambios['incidente_id'] = inc_id
                        if est_em == 'NORMAL':
                            cambios['estado_alerta'] = 'NORMAL'
                            cambios['emergencia_confirmada'] = False
            elif topico == 'motosos/comandos/meta':
                meta = json.loads(texto, parse_constant=_constante_invalida)
                if not isinstance(meta, dict):
                    return
                nombre_meta = meta.get('comando')
                valor_meta = meta.get('valor')
                req_id = meta.get('request_id')
                if (
                    nombre_meta in ('buzzer', 'vibrador', 'ventilador', 'cancelar')
                    and valor_meta in ('ON', 'OFF')
                    and isinstance(req_id, str)
                    and 0 < len(req_id) <= 96
                ):
                    ultimo_comando_meta[nombre_meta] = {
                        'request_id': req_id,
                        'uid': meta.get('uid'),
                        'valor': valor_meta,
                        'timestamp': ahora_ms,
                        'expira_en': meta.get('expira_en') or (ahora_ms + 15000),
                    }
                return
            elif topico == 'motosos/actuadores/estado':
                estado = json.loads(texto, parse_constant=_constante_invalida)
                if not isinstance(estado, dict):
                    return
                nombre, valor, etapa = (estado.get('actuador'), estado.get('valor'),
                                        estado.get('estado'))
                if (nombre not in ('buzzer', 'vibrador', 'ventilador', 'cancelar') or
                        valor not in ('ON', 'OFF') or
                        etapa not in ('RECIBIDO_ESP32', 'EJECUTADO', 'RECHAZADO')):
                    return
                limpio = {
                    'actuador': nombre,
                    'valor': valor,
                    'estado': etapa,
                    'actualizado': ahora_ms,
                    'confirmacion': estado.get('confirmacion'),
                }
                if limpio['confirmacion'] not in (
                        'MENSAJE_MQTT', 'LOGICA_FIRMWARE', 'LECTURA_SALIDA_GPIO'):
                    return
                if (nombre != 'cancelar' and etapa == 'EJECUTADO' and
                        not isinstance(estado.get('salida_gpio'), bool)):
                    return
                if etapa == 'RECIBIDO_ESP32':
                    limpio['recibido_en'] = ahora_ms
                elif etapa == 'EJECUTADO':
                    limpio['ejecutado_en'] = ahora_ms
                    if isinstance(estado.get('salida_gpio'), bool):
                        limpio['confirmado_telemetria_en'] = ahora_ms
                for campo in ('salida_gpio', 'modo', 'motivo', 'marca_tiempo_ms', 'request_id'):
                    if campo in estado:
                        limpio[campo] = estado[campo]
                meta_activa = ultimo_comando_meta.get(nombre)
                if (
                    'request_id' not in limpio
                    and isinstance(meta_activa, dict)
                    and meta_activa.get('valor') == valor
                    and ahora_ms <= (meta_activa.get('expira_en') or 0) + 5000
                ):
                    limpio['request_id'] = meta_activa['request_id']
                anterior = pendientes.setdefault('_actuadores_estado', {}).get(nombre, {})
                if anterior.get('valor') != valor or etapa == 'RECIBIDO_ESP32':
                    anterior = {}
                pendientes['_actuadores_estado'][nombre] = {**anterior, **limpio}
                evento_urgente.set()
                return
            elif topico == 'motosos/alerta':
                if texto == 'IMPACTO_DETECTADO':
                    cambios.update(
                        estado_alerta='ALERTA_PENDIENTE',
                        estado_emergencia='PREALERTA',
                        emergencia_confirmada=False,
                        prealerta_inicio_ms=ahora_ms,
                        prealerta_expira_en=ahora_ms + 5000,
                    )
                    evento_urgente.set()
                elif texto.startswith('FALSA ALARMA'):
                    cambios.update(
                        estado_alerta='FALSA_ALARMA',
                        estado_emergencia='CANCELADA',
                        emergencia_confirmada=False,
                        prealerta_expira_en=0,
                        tiempo_restante_ms=0,
                    )
                    evento_urgente.set()
                else:
                    return
            elif topico == 'motosos/emergencia/confirmada':
                if not texto.startswith('EMERGENCIA REAL'):
                    return
                cambios.update(
                    estado_alerta='EMERGENCIA_CONFIRMADA',
                    estado_emergencia='CONFIRMADA',
                    emergencia_confirmada=True,
                    prealerta_expira_en=0,
                    tiempo_restante_ms=0,
                )
                evento_urgente.set()
            elif topico == 'motosos/aceleracion':
                v = float(texto)
                if not math.isfinite(v):
                    return
                cambios['fuerza_g'] = round(v, 2)
            elif topico == 'motosos/temperatura':
                v = float(texto)
                if not math.isfinite(v):
                    return
                cambios['temperatura'] = v
            elif topico == 'motosos/pulso':
                v = int(texto)
                if not 0 <= v <= 250:
                    return
                cambios['bpm'] = v
            elif topico == 'motosos/ubicacion':
                coords = parsear_coords(texto)
                # El JSON GPS es autoridad si el firmware ya lo ha emitido.
                # El topic legado no prueba ni fecha ni vigencia del fix.
                if coords and estado_gps_v2 is None:
                    cambios.update(ubicacion=texto, gps_disponible=False,
                                   latitud=None, longitud=None)
                    if ultimo_fix != coords:
                        pendientes['_ultimo_fix_nuevo'] = {
                            'latitud': coords[0], 'longitud': coords[1],
                            'timestamp': ahora_ms, 'origen': 'GPS_ESP32',
                            'calidad': 'NO_VERIFICADA_SIN_ESTADO_GPS',
                        }
                        ultimo_fix = coords
                elif not coords and estado_gps_v2 is None:
                    cambios.update(ubicacion=texto, gps_disponible=False,
                                   latitud=None, longitud=None)
            elif topico == 'motosos/gps/estado':
                estado = json.loads(texto, parse_constant=_constante_invalida)
                if not isinstance(estado, dict):
                    return
                coords_status = None
                if estado.get('fix') is True:
                    try:
                        coords_status = parsear_coords(
                            '{},{}'.format(estado.get('latitud'), estado.get('longitud'))
                        )
                    except Exception:
                        pass
                estado = {k: estado.get(k) for k in (
                    'fix', 'estado', 'satelites', 'hdop', 'calidad',
                    'edad_fix_seg', 'recibe_nmea', 'tramas', 'checksum_invalidos',
                    'ultima_latitud', 'ultima_longitud',
                    'tipo_fix', 'satelites_visibles', 'satelites_en_uso',
                    'pdop', 'vdop', 'fecha_hora_utc', 'hora_utc',
                    'estado_receptor', 'fecha_hora_fix_utc', 'recibe_uart', 'bytes_recibidos',
                )}
                edad = estado.get('edad_fix_seg')
                valido = (estado.get('fix') is True and coords_status is not None
                          and _numero(edad, 0, 30)
                          and estado.get('recibe_nmea') is True)
                estado['fix'] = valido
                cambios['gps_estado'] = estado
                estado_gps_v2 = valido
                cambios['gps_estado_actualizado'] = ahora_ms
                cambios['gps_disponible'] = valido
                if valido:
                    cambios['latitud'], cambios['longitud'] = coords_status
                    cambios['ubicacion'] = '{:.6f}, {:.6f}'.format(*coords_status)
                    # Timestamp de adquisicion estimado, no de reintento RTDB.
                    cambios['gps_ultima_confirmacion'] = ahora_ms - int(edad * 1000)
                    pendientes['_ultimo_fix_nuevo'] = {
                        'latitud': coords_status[0], 'longitud': coords_status[1],
                        'timestamp': cambios['gps_ultima_confirmacion'], 'origen': 'GPS_ESP32',
                        'calidad': 'FIX_REPORTADO_POR_MODULO',
                        'satelites': estado.get('satelites'), 'hdop': estado.get('hdop'),
                        'fecha_hora_utc': estado.get('fecha_hora_fix_utc'),
                        'edad_fix_seg': estado.get('edad_fix_seg'),
                    }
                else:
                    cambios.update(latitud=None, longitud=None, ubicacion='Esperando fix GPS...')
            else:
                return
            if cambios:
                cambios['ultima_actualizacion'] = ahora_ms
            pendientes.update(cambios)
    except (ValueError, TypeError, UnicodeDecodeError, json.JSONDecodeError) as exc:
        print('MQTT descartado:', msg.topic, exc)


CAMPOS_VISTA_TELEMETRIA = (
    'ultima_actualizacion', 'fuerza_g', 'temperatura', 'bpm',
    'estado_alerta', 'estado_emergencia', 'tiempo_restante_ms',
    'prealerta_inicio_ms', 'prealerta_expira_en', 'incidente_id',
    'emergencia_confirmada', 'dispositivo_estado', 'firmware_version',
    'dispositivo_ultima_confirmacion',
)
CAMPOS_VISTA_GPS = (
    'ultima_actualizacion', 'latitud', 'longitud', 'gps_disponible',
    'gps_ultima_confirmacion', 'gps_estado_actualizado', 'gps_estado',
)


def guardar_pendientes(raiz):
    """Un unico update atomico; conservar fecha de recepcion incluso al reintentar."""
    with bloqueo:
        datos = pendientes.copy()
        pendientes.clear()
    if not datos:
        return False
    ultimo_nuevo = datos.pop('_ultimo_fix_nuevo', None)
    actuadores = datos.pop('_actuadores_estado', {})
    cambios = {}
    for k, v in datos.items():
        cambios['telemetria_actual/' + k] = v
        if k in CAMPOS_VISTA_TELEMETRIA:
            cambios['vistas/telemetria/' + k] = v
        if k in CAMPOS_VISTA_GPS:
            cambios['vistas/gps/' + k] = v
    if ultimo_nuevo:
        cambios['ubicacion_ultima_valida'] = ultimo_nuevo
        cambios['vistas/ultima_ubicacion'] = ultimo_nuevo
    for nombre, estado in actuadores.items():
        cambios['actuadores_estado/' + nombre] = estado
        if (
            nombre in ('buzzer', 'vibrador', 'ventilador')
            and estado.get('estado') == 'EJECUTADO'
            and isinstance(estado.get('salida_gpio'), bool)
        ):
            cambios['comandos/' + nombre] = 'ON' if estado['salida_gpio'] else 'OFF'
    try:
        raiz.update(cambios)
        print('[FIREBASE] Telemetria y estados actualizados')
        return True
    except Exception as exc:
        print('Error guardando Firebase:', type(exc).__name__)
        with bloqueo:
            for k, v in datos.items():
                pendientes.setdefault(k, v)
            if ultimo_nuevo:
                pendientes.setdefault('_ultimo_fix_nuevo', ultimo_nuevo)
            nuevos = pendientes.setdefault('_actuadores_estado', {})
            for nombre, estado in actuadores.items():
                nuevos.setdefault(nombre, estado)
        return False


def main():
    lifecycle = ServiceLifecycle('mqtt_bridge')
    firebase_admin.initialize_app(credentials.Certificate(str(CREDENTIALS)), {
        'databaseURL': DATABASE_URL,
        'httpTimeout': 12,
    })
    raiz = db.reference('moto_sos')
    estado_puente = db.reference('moto_sos/configuracion/telemetry_bridge')
    cliente = mqtt.Client(
        callback_api_version=mqtt.CallbackAPIVersion.VERSION2,
        client_id='motosos_bridge_' + uuid.uuid4().hex[:8],
    )
    cliente.on_connect = on_connect
    cliente.on_disconnect = on_disconnect
    cliente.on_message = on_message
    cliente.on_subscribe = on_subscribe
    cliente.connect(MQTT_BROKER, MQTT_PORT, MQTT_KEEPALIVE)
    cliente.loop_start()
    print('Puente Moto-SOS v2 activo')
    try:
        while not lifecycle.stop.is_set():
            evento_urgente.wait(timeout=2.0)
            evento_urgente.clear()
            ahora = int(time.time() * 1000)
            try:
                estado_puente.update({
                    'estado': 'CONECTADO' if mqtt_conectado.is_set() else 'SIN_MQTT',
                    'ultimo_latido': ahora,
                    'version': 3,
                })
                lifecycle.report('CONECTADO' if mqtt_conectado.is_set() and suscripcion_confirmada.is_set() else 'SIN_MQTT',
                                 mqtt=mqtt_conectado.is_set(), firebase=True, subscription=suscripcion_confirmada.is_set())
            except Exception as exc:
                print('Error actualizando latido del Bridge:', type(exc).__name__)
                lifecycle.report('ERROR_FIREBASE', mqtt=mqtt_conectado.is_set(),
                                 firebase=False, error=type(exc).__name__)
            guardar_pendientes(raiz)
    except KeyboardInterrupt:
        print('Deteniendo puente...')
    finally:
        try:
            estado_puente.update({
                'estado': 'DETENIDO',
                'ultimo_latido': int(time.time() * 1000),
                'version': 3,
            })
        except Exception:
            pass
        cliente.disconnect()
        cliente.loop_stop()
        lifecycle.report('DETENIDO', mqtt=False)


if __name__ == '__main__':
    main()
