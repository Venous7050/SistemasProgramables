# PROYECTO: MotoSOS
# MATERIA: Sistemas Programables
# INTEGRANTES:
# Alan Mauricio Martínez Coronado — 23240005
# Emmanuel Alejandro García Silva — 23240007
# Cristobal Guerrero Fernandez — 23240014
# OBJETIVO: Validar conversión MQTT y diagnóstico GPS sin servicios externos.
import json
import unittest
from unittest import mock

from servidor import mqtt_bridge


class Mensaje:
    def __init__(self, topic, payload):
        self.topic = topic
        self.payload = payload.encode("utf-8")


class TestMQTTBridge(unittest.TestCase):
    def setUp(self):
        mqtt_bridge.pendientes.clear()
        mqtt_bridge.ultimo_fix = None
        mqtt_bridge.estado_gps_v2 = None

    def test_validacion_coordenadas(self):
        self.assertEqual(mqtt_bridge.parsear_coords("21.1, -101.7"), (21.1, -101.7))
        self.assertIsNone(mqtt_bridge.parsear_coords("91, 0"))
        self.assertIsNone(mqtt_bridge.parsear_coords("nan, 0"))

    def test_conversion_telemetria(self):
        mqtt_bridge.on_message(None, None, Mensaje("motosos/aceleracion", "1.678"))
        mqtt_bridge.on_message(None, None, Mensaje("motosos/pulso", "72"))
        self.assertEqual(mqtt_bridge.pendientes["fuerza_g"], 1.68)
        self.assertEqual(mqtt_bridge.pendientes["bpm"], 72)

    def test_estados_del_firmware_actualizan_prealerta_cancelacion_y_confirmacion(self):
        mqtt_bridge.on_message(None, None, Mensaje('motosos/alerta', 'IMPACTO_DETECTADO'))
        self.assertEqual(mqtt_bridge.pendientes['estado_alerta'], 'ALERTA_PENDIENTE')
        self.assertFalse(mqtt_bridge.pendientes['emergencia_confirmada'])
        mqtt_bridge.on_message(None, None, Mensaje('motosos/alerta', 'FALSA ALARMA: CANCELADA REMOTAMENTE'))
        self.assertEqual(mqtt_bridge.pendientes['estado_alerta'], 'FALSA_ALARMA')
        mqtt_bridge.on_message(None, None, Mensaje('motosos/emergencia/confirmada', 'EMERGENCIA REAL: ENVIAR FOTOS Y UBICACION'))
        self.assertEqual(mqtt_bridge.pendientes['estado_alerta'], 'EMERGENCIA_CONFIRMADA')
        self.assertTrue(mqtt_bridge.pendientes['emergencia_confirmada'])

    def test_ack_logico_de_actuador_se_conserva_sin_llamarlo_estado_fisico(self):
        payload = json.dumps({
            'actuador': 'ventilador',
            'valor': 'OFF',
            'estado': 'EJECUTADO',
            'salida_gpio': False,
            'modo': 'MANUAL_TEMPORAL',
            'confirmacion': 'LECTURA_SALIDA_GPIO',
        })
        mqtt_bridge.on_message(None, None, Mensaje('motosos/actuadores/estado', payload))
        estado = mqtt_bridge.pendientes['_actuadores_estado']['ventilador']
        self.assertEqual(estado['estado'], 'EJECUTADO')
        self.assertEqual(estado['confirmacion'], 'LECTURA_SALIDA_GPIO')
        self.assertFalse(estado['salida_gpio'])

    @mock.patch("servidor.mqtt_bridge.time.time", return_value=1_800_000_000.0)
    def test_estado_gps_genera_ultimo_fix(self, _time):
        payload = json.dumps({
            "fix": True,
            "estado": "VALIDO",
            "latitud": 21.123456,
            "longitud": -101.654321,
            "satelites": 7,
            "hdop": 1.1,
            "edad_fix_seg": 0,
            "recibe_nmea": True,
            "ultima_latitud": 21.123456,
            "ultima_longitud": -101.654321,
        })
        mqtt_bridge.on_message(None, None, Mensaje("motosos/gps/estado", payload))
        self.assertTrue(mqtt_bridge.pendientes["gps_disponible"])
        self.assertEqual(mqtt_bridge.pendientes["latitud"], 21.123456)
        self.assertEqual(
            mqtt_bridge.pendientes["_ultimo_fix_nuevo"]["calidad"],
            "FIX_REPORTADO_POR_MODULO",
        )

    def test_heartbeat_dispositivo_no_se_pierde_en_el_enrutamiento(self):
        self.enviar_json('motosos/dispositivo/estado', {
            'estado': 'CONECTADO', 'firmware_version': '3.0.0-ack-gps',
        })
        self.assertEqual(mqtt_bridge.pendientes['firmware_version'], '3.0.0-ack-gps')
        self.assertIn('dispositivo_ultima_confirmacion', mqtt_bridge.pendientes)

    def enviar_json(self, topic, value):
        mqtt_bridge.on_message(None, None, Mensaje(topic, json.dumps(value)))

    def test_fix_invalido_borra_coordenadas_y_texto_legado_no_lo_rehabilita(self):
        self.enviar_json('motosos/gps/estado', {
            'fix': True, 'latitud': 21, 'longitud': -101,
            'recibe_nmea': True, 'edad_fix_seg': 1,
        })
        self.enviar_json('motosos/gps/estado', {
            'fix': True, 'latitud': 91, 'longitud': -101,
            'recibe_nmea': True, 'edad_fix_seg': 1,
        })
        mqtt_bridge.on_message(None, None, Mensaje('motosos/ubicacion', '21,-101'))
        self.assertFalse(mqtt_bridge.pendientes['gps_disponible'])
        self.assertIsNone(mqtt_bridge.pendientes['latitud'])

    def test_texto_legado_solo_es_historico_no_fix_verificado(self):
        mqtt_bridge.on_message(None, None, Mensaje('motosos/ubicacion', '21,-101'))
        self.assertFalse(mqtt_bridge.pendientes['gps_disponible'])
        self.assertNotIn('gps_ultima_confirmacion', mqtt_bridge.pendientes)

    def test_fix_caduco_o_booleano_falso_en_texto_no_es_actual(self):
        for edad, fix in [(31, True), (-1, True), (True, True), (0, 'false')]:
            self.enviar_json('motosos/gps/estado', {
                'fix': fix, 'latitud': 21, 'longitud': -101,
                'recibe_nmea': True, 'edad_fix_seg': edad,
            })
            self.assertFalse(mqtt_bridge.pendientes['gps_disponible'])

    def test_payload_retenido_o_nan_se_descarta(self):
        msg = Mensaje('motosos/aceleracion', '1.5')
        msg.retain = True
        mqtt_bridge.on_message(None, None, msg)
        self.assertEqual(mqtt_bridge.pendientes, {})
        mqtt_bridge.on_message(None, None, Mensaje('motosos/gps/estado', '{"hdop":NaN}'))
        self.assertEqual(mqtt_bridge.pendientes, {})

    @mock.patch('servidor.mqtt_bridge.time.time', return_value=1800000000)
    def test_reintento_atomico_conserva_fecha_original_y_edad_del_fix(self, _time):
        self.enviar_json('motosos/gps/estado', {
            'fix': True, 'latitud': 21, 'longitud': -101,
            'recibe_nmea': True, 'edad_fix_seg': 12,
        })
        raiz = mock.Mock()
        raiz.update.side_effect = [OSError('sin red'), None]
        self.assertFalse(mqtt_bridge.guardar_pendientes(raiz))
        _time.return_value += 120
        self.assertTrue(mqtt_bridge.guardar_pendientes(raiz))
        primero = raiz.update.call_args_list[0].args[0]
        ultimo = raiz.update.call_args_list[1].args[0]
        self.assertEqual(primero, ultimo)
        self.assertEqual(ultimo['telemetria_actual/ultima_actualizacion'], 1800000000000)
        self.assertEqual(ultimo['ubicacion_ultima_valida']['timestamp'], 1799999988000)

    def test_reintento_no_sobrescribe_ack_nuevo_con_antiguo(self):
        self.enviar_json('motosos/actuadores/estado', {
            'actuador': 'buzzer', 'valor': 'ON', 'estado': 'EJECUTADO',
            'confirmacion': 'LECTURA_SALIDA_GPIO', 'salida_gpio': True,
        })
        def falla_con_nuevo_dato(_):
            self.enviar_json('motosos/actuadores/estado', {
                'actuador': 'buzzer', 'valor': 'OFF', 'estado': 'EJECUTADO',
                'confirmacion': 'LECTURA_SALIDA_GPIO', 'salida_gpio': False,
            })
            raise OSError('sin red')
        raiz = mock.Mock()
        raiz.update.side_effect = falla_con_nuevo_dato
        self.assertFalse(mqtt_bridge.guardar_pendientes(raiz))
        self.assertEqual(mqtt_bridge.pendientes['_actuadores_estado']['buzzer']['valor'], 'OFF')


if __name__ == "__main__":
    unittest.main()
