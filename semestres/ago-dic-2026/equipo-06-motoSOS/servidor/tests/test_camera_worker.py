# PROYECTO: MotoSOS
# MATERIA: Sistemas Programables
# INTEGRANTES:
# Alan Mauricio Martínez Coronado — 23240005
# Emmanuel Alejandro García Silva — 23240007
# Cristobal Guerrero Fernandez — 23240014
# OBJETIVO: Verificar camera worker mediante pruebas automatizadas.
"""Pruebas aisladas; imagenes sinteticas, sin camara, Firebase ni Telegram."""
import time
import unittest
from collections import deque
from unittest.mock import Mock, patch

import cv2
import numpy as np

from servidor.camera_worker import CameraRuntime


class TestCameraWorker(unittest.TestCase):
    def test_fps_incluye_pausa_de_inferencia_en_lugar_de_inventar_rafaga(self):
        with patch('servidor.camera_worker.time.monotonic', return_value=10):
            self.assertEqual(CameraRuntime._fps(deque([5, 9.8, 9.9])), .67)
            self.assertEqual(CameraRuntime._fps(deque([5, 6])), 0)

    def test_reconecta_sin_abrir_otro_hilo_ni_retener_frame_desconectado(self):
        runtime = CameraRuntime()
        failed = Mock()
        failed.read.return_value = (False, None)
        recovered = Mock()

        def read():
            time.sleep(.02)
            return True, np.zeros((48, 64, 3), dtype=np.uint8)

        recovered.read.side_effect = read
        with patch('servidor.camera_worker.cv2.VideoCapture', side_effect=[failed, recovered]) as factory, \
                patch('servidor.camera_worker.requests.Session', side_effect=ValueError('fixture sin teléfono')), \
                patch('servidor.camera_worker.detectar_objetos', return_value=[]):
            try:
                runtime.start()
                reader = runtime.reader
                deadline = time.monotonic() + 4
                while runtime.raw is None and time.monotonic() < deadline:
                    time.sleep(.02)
                self.assertIs(runtime.reader, reader)
                self.assertTrue(runtime.status()['connected'])
                self.assertEqual(factory.call_count, 2)
                failed.release.assert_called_once()
            finally:
                runtime.stop()
            recovered.release.assert_called_once()

    def test_yolo_lento_no_bloquea_video_y_cajas_no_se_ponen_en_frame_nuevo(self):
        runtime = CameraRuntime()
        capture = Mock()

        def read():
            time.sleep(.02)
            return True, np.zeros((48, 64, 3), dtype=np.uint8)

        def detect(*args):
            time.sleep(.4)
            return [{'clase': 'person', 'descripcion': 'Persona', 'confianza': .9, 'bbox': [1, 1, 30, 30]}]

        capture.read.side_effect = read
        with patch('servidor.camera_worker.cv2.VideoCapture', return_value=capture), \
                patch('servidor.camera_worker.detectar_objetos', side_effect=detect), \
                patch('servidor.camera_worker._dibujar') as draw:
            try:
                runtime.start()
                time.sleep(.65)
                start = time.monotonic()
                first = runtime.frame()
                time.sleep(.08)
                second = runtime.frame()
                self.assertLess(time.monotonic() - start, .3)
                self.assertGreater(second['sequence'], first['sequence'])
                self.assertGreater(second['sequence'], second['analysisSequence'])
                self.assertTrue(second['analysisJpeg'])
                self.assertGreater(second['sourceFps'], 3)
                # Dibujar se ejecuta en inferencia, nunca al servir el frame actual.
                self.assertEqual(draw.call_count, 1)
            finally:
                runtime.stop()

    def test_captura_usa_frame_video_si_falla_instantanea(self):
        runtime = CameraRuntime()
        image = np.zeros((48, 64, 3), dtype=np.uint8)
        with patch.object(runtime, '_photo_frame', side_effect=OSError('sin snapshot')), \
                patch.object(runtime, '_video_frame', return_value=image) as video, \
                patch('servidor.camera_worker.analizar_imagen', return_value={'estado': 'OK'}):
            result = runtime.capture()
        video.assert_called_once()
        self.assertTrue(result['jpeg'])

    def test_un_stream_compartido_analisis_automatico_y_liberacion(self):
        runtime = CameraRuntime()
        runtime.max_fps = 10
        capture = Mock()
        image = np.zeros((48, 64, 3), dtype=np.uint8)

        def read():
            time.sleep(.015)
            return True, image

        capture.read.side_effect = read
        objects = [{'clase': 'person', 'descripcion': 'Persona', 'confianza': .9, 'bbox': [10, 10, 60, 80]}]
        with patch('servidor.camera_worker.cv2.VideoCapture', return_value=capture) as factory, \
                patch('servidor.camera_worker.detectar_objetos', return_value=objects) as detect:
            try:
                runtime.start()
                runtime.start()
                deadline = time.monotonic() + 2
                while not runtime.analysis_at and time.monotonic() < deadline:
                    time.sleep(.01)
                frame = runtime.frame()
                self.assertTrue(frame['connected'])
                self.assertEqual(frame['objectCount'], 1)
                self.assertEqual(frame['yolo'], 'ACTIVO')
                self.assertTrue(frame['jpeg'])
                self.assertTrue(detect.called)
                self.assertEqual(factory.call_count, 1)
            finally:
                runtime.stop()
            capture.release.assert_called_once()
            self.assertIsNone(runtime.raw)
            self.assertFalse(runtime.reader.is_alive())
            self.assertFalse(runtime.analyzer.is_alive())

    def test_no_muestra_cajas_ni_frames_antiguos_tras_desconexion(self):
        runtime = CameraRuntime()
        runtime.raw = np.zeros((48, 64, 3), dtype=np.uint8)
        runtime.frame_at = int(time.time() * 1000) - 4000
        runtime.objects = [{'clase': 'person'}]
        runtime.analysis_at = runtime.frame_at
        status = runtime.status()
        self.assertFalse(status['connected'])
        self.assertEqual(status['objects'], [])
        self.assertEqual(status['analysisFps'], 0)

    def test_captura_sin_visores_no_inicia_stream_y_conserva_analisis(self):
        runtime = CameraRuntime()
        _, encoded = cv2.imencode('.jpg', np.zeros((48, 64, 3), dtype=np.uint8))
        response = Mock(status_code=200, headers={'Content-Type': 'image/jpeg'})
        response.iter_content.return_value = [encoded.tobytes()]
        response.__enter__ = Mock(return_value=response)
        response.__exit__ = Mock(return_value=False)
        session = Mock()
        session.get.return_value = response
        session.__enter__ = Mock(return_value=session)
        session.__exit__ = Mock(return_value=False)
        with patch('servidor.camera_worker.requests.Session', return_value=session), \
                patch('servidor.camera_worker.analizar_imagen', return_value={'estado': 'OK', 'objetos': []}):
            result = runtime.capture()
        self.assertTrue(result['jpeg'])
        self.assertEqual(result['analysis']['estado'], 'OK')
        self.assertIsNone(runtime.reader)


if __name__ == '__main__':
    unittest.main()
