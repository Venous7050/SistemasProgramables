# PROYECTO: MotoSOS
# MATERIA: Sistemas Programables
# INTEGRANTES:
# Alan Mauricio Martínez Coronado — 23240005
# Emmanuel Alejandro García Silva — 23240007
# Cristobal Guerrero Fernandez — 23240014
# OBJETIVO: Validar Pruebas funcionales obligatorias A-H (auditoría integral MotoSOS).
import importlib.util
import json
import sys
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest import mock

from servidor import command_requests, emergency_notifier, mqtt_bridge
from tests.test_actuadores import FakePin
from tests.test_command_requests import MemoryReference

FIRMWARE = Path(__file__).resolve().parents[2] / 'firmware'
if str(FIRMWARE) not in sys.path:
    sys.path.insert(0, str(FIRMWARE))
import config
from emergencias import GestorEmergencias


class MensajeMQTT:
    def __init__(self, topic: str, payload: str, retain: bool = False):
        self.topic = topic
        self.payload = payload.encode('utf-8')
        self.retain = retain


class TestIntegracionCodex(unittest.TestCase):
    def setUp(self):
        mqtt_bridge.pendientes.clear()
        mqtt_bridge.ultimo_comando_meta.clear()
        mqtt_bridge.ultimo_fix = None
        mqtt_bridge.estado_gps_v2 = None

        modules = {
            'machine': SimpleNamespace(Pin=FakePin, SoftI2C=mock.Mock(), UART=mock.Mock()),
            'ujson': json,
            'comunicaciones': SimpleNamespace(EnlaceMQTT=mock.Mock()),
            'sensores': SimpleNamespace(
                MPU6050Sensor=mock.Mock(),
                SensorPulsoMAX30102=mock.Mock(),
                TemperaturaDHT=mock.Mock(),
            ),
        }
        with mock.patch.dict(sys.modules, modules):
            spec = importlib.util.spec_from_file_location('app_codex_prueba', FIRMWARE / 'app.py')
            self.module = importlib.util.module_from_spec(spec)
            spec.loader.exec_module(self.module)

        self.app = self.module.MotoSOSApp.__new__(self.module.MotoSOSApp)
        self.app.salida = self.module.Actuadores()
        self.app.emergencia = GestorEmergencias()
        self.app.mqtt = mock.Mock()
        self.app.fuerza_g = 1.0
        self.app.temperatura = 28.0
        self.app.max = SimpleNamespace(bpm=75)
        self.app.gps = SimpleNamespace(
            latitud=21.12,
            longitud=-101.68,
            ubicacion=lambda _ahora: '21.120000, -101.680000',
            estado=lambda _ahora: {'fix': True, 'estado': 'VALIDO'},
            tiene_fix=lambda _ahora: True,
            resumen=lambda _ahora: {'fix': True, 'estado': 'VALIDO'},
        )
        self.app._comandos_procesados = []
        clock = mock.patch.object(self.module.time, 'ticks_ms', return_value=1000, create=True)
        clock.start()
        self.addCleanup(clock.stop)

    def _acks_actuador(self):
        return [
            json.loads(call.args[1])
            for call in self.app.mqtt.publicar.call_args_list
            if call.args[0] == config.TOP_ACTUADORES_ESTADO
        ]

    # -------------------------------------------------------------------------
    # PRUEBA A — Control manual independiente y separación de detección automática
    # -------------------------------------------------------------------------
    def test_prueba_a_control_manual_independiente_sin_disparar_buzzer_ni_accidente(self):
        # 1. Encender vibrador manualmente -> solo vibrador ON; buzzer y ventilador OFF
        self.app._recibir_comando(b'motosos/vibrador/cmd', b'ON')
        self.assertTrue(self.app.salida.vibrador_activo)
        self.assertFalse(self.app.salida.buzzer_activo)
        self.assertFalse(self.app.salida.ventilador_activo)
        self.assertEqual(self.app.emergencia.estado_actual(1000)['estado'], 'NORMAL')

        # Simular vibración mecánica del propio motor en el MPU6050 (ej. 1.9 G a los 3 s):
        # NO debe disparar IMPACTO_DETECTADO ni encender el buzzer.
        ahora_3s = 3000
        evento = self.app.emergencia.actualizar(
            1.9,
            self.app.salida.boton_presionado(),
            ahora_3s,
            bloqueo_manual=self.app.salida.bloqueo_impacto_manual(ahora_3s),
        )
        self.assertIsNone(evento)
        self.assertFalse(self.app.salida.buzzer_activo)
        self.assertEqual(self.app.emergencia.estado_actual(ahora_3s)['estado'], 'NORMAL')

        # 2. Apagar vibrador manualmente -> todo OFF
        self.app._recibir_comando(b'motosos/vibrador/cmd', b'OFF')
        self.assertFalse(self.app.salida.vibrador_activo)
        self.assertFalse(self.app.salida.buzzer_activo)

        # 3. Encender y apagar buzzer manualmente -> solo buzzer cambia
        self.app._recibir_comando(b'motosos/buzzer/cmd', b'ON')
        self.assertTrue(self.app.salida.buzzer_activo)
        self.assertFalse(self.app.salida.vibrador_activo)
        self.assertFalse(self.app.salida.ventilador_activo)
        self.app._recibir_comando(b'motosos/buzzer/cmd', b'OFF')
        self.assertFalse(self.app.salida.buzzer_activo)

        # 4. Encender y apagar ventilador manualmente -> solo ventilador cambia
        self.app._recibir_comando(b'motosos/ventilador/cmd', b'ON')
        self.assertTrue(self.app.salida.ventilador_activo)
        self.assertFalse(self.app.salida.buzzer_activo)
        self.assertFalse(self.app.salida.vibrador_activo)
        self.app._recibir_comando(b'motosos/ventilador/cmd', b'OFF')
        self.assertFalse(self.app.salida.ventilador_activo)

    # -------------------------------------------------------------------------
    # PRUEBA B — Estado real vs orden publicada y correlación por request_id
    # -------------------------------------------------------------------------
    def test_prueba_b_correlacion_request_id_vencimiento_y_estado_gpio_real(self):
        # 1. Publicar metadatos de comando con request_id en el bridge
        req_id = 'req-vibrador-001'
        mqtt_bridge.on_message(
            None,
            None,
            MensajeMQTT(
                'motosos/comandos/meta',
                json.dumps({
                    'comando': 'vibrador',
                    'valor': 'ON',
                    'request_id': req_id,
                    'uid': 'operador-1',
                    'expira_en': int(mqtt_bridge.time.time() * 1000) + 15000,
                }),
            ),
        )
        # 2. El ESP32 confirma ejecución física en GPIO
        self.app.mqtt.reset_mock()
        self.app._recibir_comando(b'motosos/vibrador/cmd', b'ON')
        for call in self.app.mqtt.publicar.call_args_list:
            topico = call.args[0].decode('utf-8') if isinstance(call.args[0], bytes) else call.args[0]
            mqtt_bridge.on_message(None, None, MensajeMQTT(topico, str(call.args[1])))

        estado_rtdb = mqtt_bridge.pendientes['_actuadores_estado']['vibrador']
        self.assertEqual(estado_rtdb['estado'], 'EJECUTADO')
        self.assertTrue(estado_rtdb['salida_gpio'])
        self.assertEqual(estado_rtdb['request_id'], req_id)

        # 3. Una orden vencida en JSON es rechazada por el ESP32 y no enciende el actuador
        self.app._recibir_comando(b'motosos/vibrador/cmd', b'OFF')
        self.app.mqtt.reset_mock()
        self.app._recibir_comando(
            b'motosos/vibrador/cmd',
            json.dumps({'valor': 'ON', 'request_id': 'req-vencido', 'vencido': True}).encode(),
        )
        self.assertFalse(self.app.salida.vibrador_activo)
        ultimo_ack = self._acks_actuador()[-1]
        self.assertEqual(ultimo_ack['estado'], 'RECHAZADO')
        self.assertEqual(ultimo_ack['motivo'], 'COMANDO_VENCIDO')

    # -------------------------------------------------------------------------
    # PRUEBA C — Cancelación de prealerta desde botón físico y desde la web
    # -------------------------------------------------------------------------
    def test_prueba_c_cancelacion_prealerta_fisica_y_web_e_intento_tardio(self):
        # Pasada la ventana de inmunidad manual, un impacto real (2.5 G) inicia PREALERTA
        t0 = 10_000
        ev = self.app.emergencia.actualizar(2.5, False, t0, bloqueo_manual=False)
        self.assertEqual(ev, 'IMPACTO_DETECTADO')
        self.app._manejar_evento(ev, t0)
        acks_alerta = self._acks_actuador()
        self.assertEqual(len(acks_alerta), 2)
        for ack in acks_alerta:
            self.assertEqual(ack['estado'], 'EJECUTADO')
            self.assertTrue(ack['salida_gpio'])
            self.assertEqual(ack['modo'], 'SEGURIDAD')
            self.assertEqual(ack['motivo'], 'PREALERTA_ACTIVA')
            self.assertEqual(ack['marca_tiempo_ms'], t0)
            mqtt_bridge.on_message(
                None,
                None,
                MensajeMQTT('motosos/actuadores/estado', json.dumps(ack)),
            )
        self.assertTrue(mqtt_bridge.pendientes['_actuadores_estado']['buzzer']['salida_gpio'])
        self.assertEqual(mqtt_bridge.pendientes['_actuadores_estado']['buzzer']['modo'], 'SEGURIDAD')
        self.assertTrue(mqtt_bridge.pendientes['_actuadores_estado']['vibrador']['salida_gpio'])
        self.assertEqual(mqtt_bridge.pendientes['_actuadores_estado']['vibrador']['modo'], 'SEGURIDAD')
        self.assertEqual(self.app.emergencia.estado_actual(t0 + 500)['estado'], 'PREALERTA')
        self.assertGreater(self.app.emergencia.tiempo_restante_ms(t0 + 500), 4000)
        self.assertTrue(self.app.salida.buzzer_activo)
        self.assertTrue(self.app.salida.vibrador_activo)

        # Cancelación desde botón físico antes de vencer los 5 s
        ev_cancel = self.app.emergencia.actualizar(1.0, True, t0 + 1500, bloqueo_manual=False)
        self.assertEqual(ev_cancel, 'FALSA ALARMA: CANCELADA POR EL PILOTO')
        self.app._manejar_evento(ev_cancel, t0 + 1500)
        self.assertEqual(self.app.emergencia.estado_actual(t0 + 1500)['estado'], 'CANCELADA')
        self.assertFalse(self.app.salida.buzzer_activo)
        self.assertFalse(self.app.salida.vibrador_activo)
        # Verificar que al pasar los 5 s NO se confirma accidente
        self.assertIsNone(
            self.app.emergencia.actualizar(1.0, False, t0 + 6000, bloqueo_manual=False)
        )

        # Nuevo incidente: cancelación desde la interfaz web (MQTT cancelar/cmd)
        t1 = 20_000
        with mock.patch.object(self.module.time, 'ticks_ms', return_value=t1 + 1000, create=True):
            ev2 = self.app.emergencia.actualizar(2.6, False, t1, bloqueo_manual=False)
            self.assertEqual(ev2, 'IMPACTO_DETECTADO')
            self.app._manejar_evento(ev2, t1)
            inc_id = self.app.emergencia.incidente_id
            self.assertIsNotNone(inc_id)

            self.app._recibir_comando(b'motosos/cancelar/cmd', b'ON')
            self.assertEqual(self.app.emergencia.estado_actual(t1 + 1000)['estado'], 'CANCELADA')
            self.assertFalse(self.app.salida.buzzer_activo)
            self.assertFalse(self.app.salida.vibrador_activo)
            self.assertIsNone(
                self.app.emergencia.actualizar(1.0, False, t1 + 6000, bloqueo_manual=False)
            )

    # -------------------------------------------------------------------------
    # PRUEBA D, E y F — Accidente confirmado y almacenamiento privado local de foto
    # -------------------------------------------------------------------------
    def test_prueba_d_f_accidente_confirmado_y_evidencia_local_privada(self):
        t0 = 30_000
        ev = self.app.emergencia.actualizar(2.8, False, t0, bloqueo_manual=False)
        self.assertEqual(ev, 'IMPACTO_DETECTADO')
        self.app._manejar_evento(ev, t0)
        ev_conf = self.app.emergencia.actualizar(1.0, False, t0 + 5001, bloqueo_manual=False)
        self.assertEqual(ev_conf, 'EMERGENCIA_CONFIRMADA')
        self.app._manejar_evento(ev_conf, t0 + 5001)
        self.assertEqual(self.app.emergencia.estado_actual(t0 + 5001)['estado'], 'CONFIRMADA')
        # Una vez confirmada, cancelar por web es rechazado
        self.app.mqtt.reset_mock()
        with mock.patch.object(self.module.time, 'ticks_ms', return_value=t0 + 5500, create=True):
            self.app._recibir_comando(b'motosos/cancelar/cmd', b'ON')
        self.assertEqual(self._acks_actuador()[-1]['estado'], 'RECHAZADO')

        # Verificar que almacenar_foto_storage registra estado GUARDADO para evidencia local
        with tempfile.TemporaryDirectory() as tmp:
            foto = Path(tmp) / 'evento_test.jpg'
            foto.write_bytes(b'\xff\xd8\xff\xe0\x00\x10JFIF\x00\xff\xd9')
            with mock.patch.object(emergency_notifier, 'FIREBASE_STORAGE_BUCKET', ''):
                meta = emergency_notifier.almacenar_foto_storage(foto, 'evento_test')
            self.assertEqual(meta['estado'], 'GUARDADO')
            self.assertEqual(meta['origen'], 'LOCAL_PRIVADO')
            self.assertEqual(meta['ruta'], 'moto_sos/evidencias/evento_test.jpg')

    # -------------------------------------------------------------------------
    # PRUEBA G y H — Seguridad, permisos y reconexión sin re-ejecución
    # -------------------------------------------------------------------------
    def test_prueba_g_h_seguridad_y_reconexion_sin_reenvio_de_ordenes_antiguas(self):
        # 1. Mensaje MQTT retenido es ignorado al reconectar
        mqtt_bridge.on_message(
            None, None, MensajeMQTT('motosos/alerta', 'IMPACTO_DETECTADO', retain=True)
        )
        self.assertEqual(mqtt_bridge.pendientes, {})

        # 2. Un comando con el mismo request_id duplicado al reconectar no se reaplica
        self.app.mqtt.reset_mock()
        payload = json.dumps({'valor': 'ON', 'request_id': 'uuid-unico-123'}).encode()
        self.app._recibir_comando(b'motosos/ventilador/cmd', payload)
        self.assertTrue(self.app.salida.ventilador_activo)
        self.app._recibir_comando(b'motosos/ventilador/cmd', payload)
        self.assertEqual(self._acks_actuador()[-1]['estado'], 'RECHAZADO')
        self.assertEqual(self._acks_actuador()[-1]['motivo'], 'COMANDO_DUPLICADO')

        # 3. Usuario sin permiso enviar_comandos es rechazado en ProcesadorSolicitudes
        ahora = 1_800_000_000_000
        raiz = MemoryReference({
            'usuarios': {'lector': {'activo': True, 'permisos': {'enviar_comandos': False}}},
            'telemetria_actual': {'estado_alerta': 'NORMAL', 'ultima_actualizacion': ahora},
        })
        publicar = mock.Mock(return_value=True)
        usuario = SimpleNamespace(disabled=False, custom_claims={'motosos_active': True})
        proc = command_requests.ProcesadorSolicitudes(
            raiz,
            publicar,
            {'vibrador': 'motosos/vibrador/cmd'},
            obtener_usuario=lambda _uid: usuario,
            reloj=lambda: ahora,
        )
        solicitud = {
            'timestamp': ahora,
            'expira_en': ahora + 15000,
            'estado': 'PENDIENTE',
            'comando': 'vibrador',
            'valor': 'ON',
        }
        raiz.child('solicitudes_comando/lector/req-1').set(solicitud)
        proc.procesar('lector', 'req-1', solicitud)
        res = raiz.child('solicitudes_comando/lector/req-1').get()
        self.assertEqual(res['estado'], 'RECHAZADO')
        self.assertEqual(res['codigo'], 'permission-denied')
        publicar.assert_not_called()


if __name__ == '__main__':
    unittest.main()
