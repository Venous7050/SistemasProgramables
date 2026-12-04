# PROYECTO: MotoSOS
# MATERIA: Sistemas Programables
# INTEGRANTES:
# Alan Mauricio Martínez Coronado — 23240005
# Emmanuel Alejandro García Silva — 23240007
# Cristobal Guerrero Fernandez — 23240014
# OBJETIVO: Publicar sensores y diagnostico GPS cada dos segundos.
import ujson
import config


def publicar_gps(mqtt, gps, ahora):
    mqtt.publicar(config.TOP_UBICACION, gps.ubicacion(ahora))
    mqtt.publicar(config.TOP_GPS_ESTADO, ujson.dumps(gps.estado(ahora)))


def publicar_telemetria(mqtt, fuerza_g, temperatura, bpm, gps, ahora,
                        salida=None, emergencia=None):
    if fuerza_g is not None:
        mqtt.publicar(config.TOP_ACELERACION, fuerza_g)
    if temperatura is not None:
        mqtt.publicar(config.TOP_TEMPERATURA, temperatura)
    mqtt.publicar(config.TOP_PULSO, bpm)
    publicar_gps(mqtt, gps, ahora)
    estado_disp = {
        'estado': 'CONECTADO',
        'firmware_version': config.VERSION_FIRMWARE,
        'marca_tiempo_ms': ahora,
    }
    if salida is not None and hasattr(salida, 'resumen_estados'):
        estado_disp['actuadores'] = salida.resumen_estados()
    if emergencia is not None and hasattr(emergencia, 'estado_actual'):
        estado_disp['emergencia'] = emergencia.estado_actual(ahora)
    mqtt.publicar(config.TOP_DISPOSITIVO_ESTADO, ujson.dumps(estado_disp))
    print('Telemetria: G={}, Temp={}, BPM={}, GPS={}'.format(
        fuerza_g, temperatura, bpm, gps.estado(ahora)['estado']))
