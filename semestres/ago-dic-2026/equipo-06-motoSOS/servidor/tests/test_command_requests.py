# PROYECTO: MotoSOS
# MATERIA: Sistemas Programables
# INTEGRANTES:
# Alan Mauricio Martínez Coronado — 23240005
# Emmanuel Alejandro García Silva — 23240007
# Cristobal Guerrero Fernandez — 23240014
# OBJETIVO: Verificar command requests mediante pruebas automatizadas.
import copy
import unittest
from types import SimpleNamespace
from unittest.mock import Mock

from servidor.command_requests import ProcesadorSolicitudes


class MemoryReference:
    def __init__(self, data, path=()):
        self.data, self.path = data, path

    def child(self, path):
        return MemoryReference(self.data, self.path + tuple(path.split('/')))

    def get(self):
        value = self.data
        for part in self.path:
            value = value.get(part) if isinstance(value, dict) else None
        return copy.deepcopy(value)

    def set(self, value):
        target = self.data
        for part in self.path[:-1]:
            target = target.setdefault(part, {})
        target[self.path[-1]] = copy.deepcopy(value)

    def update(self, values):
        self.set({**(self.get() or {}), **values})

    def transaction(self, callback):
        value = callback(self.get())
        self.set(value)
        return copy.deepcopy(value)

    def push(self, value):
        self.child(str(len(self.get() or {}))).set(value)


class TestCommandRequests(unittest.TestCase):
    def setUp(self):
        self.now = 1800000000000
        self.root = MemoryReference({'usuarios': {'operator': {'activo': True, 'permisos': {'enviar_comandos': True}}}, 'telemetria_actual': {'estado_alerta': 'ALERTA_PENDIENTE', 'ultima_actualizacion': self.now}})
        self.publish = Mock(return_value=True)
        self.user = SimpleNamespace(disabled=False, custom_claims={'motosos_active': True})
        self.processor = ProcesadorSolicitudes(self.root, self.publish, {name: f'motosos/{name}/cmd' for name in ('buzzer', 'vibrador', 'ventilador', 'cancelar')}, obtener_usuario=lambda uid: self.user, reloj=lambda: self.now)

    def request(self, command='buzzer', value='ON', **changes):
        item = {'timestamp': self.now, 'expira_en': self.now + 15000, 'estado': 'PENDIENTE', 'comando': command, 'valor': value, **changes}
        ref = self.root.child('solicitudes_comando/operator/request')
        ref.set(item)
        self.processor.procesar('operator', 'request', item)
        return ref.get()

    def test_all_contract_commands_publish_once_and_ack_only_broker(self):
        for command in ('buzzer', 'vibrador', 'ventilador', 'cancelar'):
            for value in ('ON', 'OFF') if command != 'cancelar' else ('ON',):
                with self.subTest(command=command, value=value):
                    self.publish.reset_mock()
                    result = self.request(command, value)
                    self.publish.assert_called_once_with(command, value)
                    self.assertEqual(result['estado'], 'PUBLICADO_MQTT')
                    self.assertEqual(result['topico'], f'motosos/{command}/cmd')

    def test_completed_request_is_not_replayed(self):
        result = self.request()
        self.processor.procesar('operator', 'request', result)
        self.publish.assert_called_once()

    def test_stale_pending_event_cannot_claim_an_already_processing_request(self):
        self.root.child('solicitudes_comando/operator/request').set({'estado': 'PROCESANDO', 'bridge_id': self.processor.instancia, 'claim_id': 'older-attempt'})
        self.processor.procesar('operator', 'request', {'estado': 'PENDIENTE'})
        self.publish.assert_not_called()

    def test_expired_request_never_reaches_mqtt(self):
        result = self.request(expira_en=self.now - 1)
        self.assertEqual(result['estado'], 'EXPIRADO')
        self.publish.assert_not_called()

    def test_inactive_or_unauthorized_user_is_rejected(self):
        self.root.child('usuarios/operator/permisos/enviar_comandos').set(False)
        self.assertEqual(self.request()['codigo'], 'permission-denied')
        self.publish.assert_not_called()

    def test_perfil_bloqueado_o_version_revocada_no_publica(self):
        for changes in ({'acceso_bloqueado': True}, {'version_sesion': 2}):
            perfil = {'activo': True, 'permisos': {'enviar_comandos': True}, **changes}
            self.root.child('usuarios/operator').set(perfil)
            self.assertEqual(self.request()['codigo'], 'permission-denied')
        self.publish.assert_not_called()

    def test_confirmed_or_stale_emergency_cannot_be_cancelled(self):
        for telemetry in ({'estado_alerta': 'EMERGENCIA_CONFIRMADA', 'ultima_actualizacion': self.now}, {'estado_alerta': 'ALERTA_PENDIENTE', 'ultima_actualizacion': self.now - 16000}, {'estado_alerta': 'ALERTA_PENDIENTE', 'ultima_actualizacion': self.now, 'emergencia_confirmada': True}):
            self.root.child('telemetria_actual').set(telemetry)
            self.assertEqual(self.request('cancelar')['codigo'], 'failed-precondition')
        self.publish.assert_not_called()

    def test_broker_failure_is_reported_and_not_retried(self):
        self.publish.return_value = False
        result = self.request()
        self.assertEqual(result['estado'], 'ERROR')
        self.assertEqual(result['codigo'], 'mqtt-unavailable')
        self.processor.procesar('operator', 'request', result)
        self.publish.assert_called_once()

    def test_rate_limit_is_enforced(self):
        self.root.child('limites_funciones/operator/procesarComando').set({'windowStart': self.now, 'count': 30})
        self.assertEqual(self.request()['codigo'], 'resource-exhausted')
        self.publish.assert_not_called()

    def test_interrupted_request_is_not_republished_after_restart(self):
        self.processor.procesar('operator', 'request', {'estado': 'PROCESANDO', 'bridge_id': 'old-process'})
        self.publish.assert_not_called()


if __name__ == '__main__':
    unittest.main()
