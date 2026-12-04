# PROYECTO: MotoSOS
# MATERIA: Sistemas Programables
# INTEGRANTES:
# Alan Mauricio Martínez Coronado — 23240005
# Emmanuel Alejandro García Silva — 23240007
# Cristobal Guerrero Fernandez — 23240014
# OBJETIVO: Validar registros, fallos externos y deduplicación de emergencias.
import queue
import tempfile
import unittest
from datetime import datetime, timezone
from pathlib import Path
from unittest import mock

import requests
import cv2
import numpy as np

from servidor import emergency_notifier as notifier


class Mensaje:
    topic = notifier.TOPIC_EMERGENCY
    payload = b"EMERGENCIA REAL: ENVIAR FOTOS Y UBICACION"


class TestEmergencyNotifier(unittest.TestCase):
    def test_proyeccion_ia_conserva_tipo_sin_notificar_ni_modificar_original(self):
        for tipo in ('SIMULACRO', 'CAPTURA_MANUAL', 'EMERGENCIA_CONFIRMADA'):
            with self.subTest(tipo=tipo), mock.patch.object(notifier.db, 'reference') as reference, \
                    mock.patch.object(notifier, 'notificar_texto_telegram') as notify:
                source = {'timestamp': 123, 'tipo': tipo, 'analisis_ia': {'estado': 'OK'}}
                notifier.proyectar_evento_vistas('fixture', source)
                updates = reference.return_value.update.call_args.args[0]
                self.assertEqual(updates['analisis/fixture']['tipo'], tipo)
                self.assertEqual(source, {'timestamp': 123, 'tipo': tipo, 'analisis_ia': {'estado': 'OK'}})
                notify.assert_not_called()

    def test_camara_ausente_no_impide_registro_ni_aviso_y_no_depende_de_un_visor(self):
        order = []
        event = mock.Mock(key='incident-camera-offline')
        event.set.side_effect = lambda _: order.append('registro')
        event.get.return_value = {'tipo': 'EMERGENCIA_CONFIRMADA'}
        history = mock.Mock()
        history.push.return_value = event
        other = mock.Mock()
        other.get.return_value = {}

        def alert(_):
            order.append('aviso')
            return {'estado': 'ENVIADO'}

        def unavailable(_):
            order.append('camara')
            return None

        with mock.patch.object(notifier.db, 'reference', side_effect=lambda path: history if path.endswith('historico_accidentes') else other), \
                mock.patch.object(notifier, 'notificar_texto_telegram', side_effect=alert), \
                mock.patch.object(notifier, 'notificar_foto_telegram') as photo_notice, \
                mock.patch.object(notifier, 'capturar_foto', side_effect=unavailable), \
                mock.patch.object(notifier, 'proyectar_evento_vistas') as project:
            notifier.registrar_accidente(datetime.now(timezone.utc))
        self.assertEqual(order, ['registro', 'aviso', 'camara'])
        photo_notice.assert_not_called()
        self.assertTrue(any(call.args[0].get('estado') == 'NOTIFICADO' for call in event.update.call_args_list))
        project.assert_called_once()

    def test_captura_se_recupera_en_la_siguiente_llamada(self):
        _, encoded = cv2.imencode('.jpg', np.zeros((48, 64, 3), dtype=np.uint8))
        response = mock.Mock(content=encoded.tobytes())
        with tempfile.TemporaryDirectory() as temp, \
                mock.patch.object(notifier, 'obtener_urls_camara', return_value=('http://camera.local/shot.jpg', '')), \
                mock.patch.object(notifier.requests, 'get', side_effect=[requests.Timeout(), response]):
            path = Path(temp) / 'captura.jpg'
            self.assertIsNone(notifier.capturar_foto(path))
            self.assertEqual(notifier.capturar_foto(path), path)
            self.assertEqual(cv2.imread(str(path)).shape, (48, 64, 3))

    def test_foto_desde_video_opencv_libera_el_stream(self):
        capture = mock.Mock()
        capture.read.return_value = (True, np.zeros((48, 64, 3), dtype=np.uint8))
        with tempfile.TemporaryDirectory() as temp, \
                mock.patch.object(notifier, 'obtener_urls_camara', return_value=('', 'http://camera.local/video')), \
                mock.patch.object(notifier.cv2, 'VideoCapture', return_value=capture) as constructor:
            path = Path(temp) / 'fotograma.jpg'
            self.assertEqual(notifier.capturar_foto(path), path)
            self.assertEqual(constructor.call_args.args[0], 'http://camera.local/video')
            capture.release.assert_called_once()
    def setUp(self):
        notifier.LAST_EMERGENCY = 0.0
        while True:
            try:
                notifier.QUEUE.get_nowait()
                notifier.QUEUE.task_done()
            except queue.Empty:
                break

    def test_registro_firebase_puro(self):
        fecha = datetime(2026, 10, 30, 12, 0, tzinfo=timezone.utc)
        telemetria = {
            "fuerza_g": 1.8,
            "temperatura": 28,
            "bpm": 74,
            "latitud": 21.12,
            "longitud": -101.68,
            "gps_disponible": True,
            "gps_ultima_confirmacion": int(fecha.timestamp() * 1000),
            "gps_estado": {"fix": True, "estado": "VALIDO"},
        }
        datos, mensaje = notifier.construir_registro_accidente(
            telemetria, fecha, simulacro=False
        )
        self.assertEqual(datos["tipo"], "EMERGENCIA_CONFIRMADA")
        self.assertEqual(datos["ubicacion_tipo"], "GPS_ACTUAL")
        self.assertEqual(datos["analisis_ia"]["estado"], "PENDIENTE")
        self.assertIn("21.120000", mensaje)

    def test_fallo_camara_no_lanza_excepcion(self):
        with tempfile.TemporaryDirectory() as temporal:
            destino = Path(temporal) / "foto.jpg"
            with (
                mock.patch.object(notifier, "obtener_urls_camara", return_value=("http://camara/shot.jpg", "")),
                mock.patch.object(
                    notifier.requests,
                    "get",
                    side_effect=requests.RequestException("sin red"),
                ),
            ):
                self.assertIsNone(notifier.capturar_foto(destino))

    def test_fallo_telegram_se_registra(self):
        with mock.patch.object(notifier, "_telegram_post", side_effect=TimeoutError("timeout")):
            resultado = notifier.notificar_texto_telegram("prueba")
        self.assertEqual(resultado["estado"], "ERROR")

    @mock.patch("servidor.emergency_notifier.time.monotonic", side_effect=[100.0, 105.0])
    def test_emergencia_duplicada_se_descarta(self, _monotonic):
        notifier.on_message(None, None, Mensaje())
        notifier.on_message(None, None, Mensaje())
        self.assertEqual(notifier.QUEUE.qsize(), 1)


if __name__ == "__main__":
    unittest.main()
