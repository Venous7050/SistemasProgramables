# PROYECTO: MotoSOS
# MATERIA: Sistemas Programables
# INTEGRANTES:
# Alan Mauricio Martínez Coronado — 23240005
# Emmanuel Alejandro García Silva — 23240007
# Cristobal Guerrero Fernandez — 23240014
# OBJETIVO: Implementar camera worker en Servidor\servidor.
"""Motor privado del gateway: JSON por stdin/stdout, sin puerto de red ni MQTT.

Una captura MJPEG y el fotograma mas reciente; YOLO compartido con capturas.
El proceso existe bajo demanda. EOF del gateway libera camara e hilos.
"""
from __future__ import annotations

import base64
from collections import deque
from concurrent.futures import ThreadPoolExecutor
import json
import logging
import math
import os
from pathlib import Path
import sys
import tempfile
import threading
import time
from uuid import uuid4

import cv2
import numpy as np
import requests

from servidor.configuracion import obtener_urls_camara
from servidor.ia.vision_ia import (
    _dibujar, _rotar, _load_yolo, analizar_imagen, detectar_objetos,
)


def numero(nombre, defecto, minimo, maximo):
    try:
        value = float(os.getenv(nombre, defecto))
        return max(minimo, min(maximo, value)) if math.isfinite(value) else defecto
    except ValueError:
        return defecto


class CameraRuntime:
    def __init__(self):
        self.lock = threading.Lock()
        self.lifecycle = threading.Lock()
        self.stop_event = threading.Event()
        self.reader = self.analyzer = None
        self.raw = None
        self.frame_at = 0
        self.sequence = 0
        self.capture_id = None
        self.frame_times = deque()
        self.analysis_times = deque()
        self.source_interval_ms = 0
        self.analysis_sequence = 0
        self.analysis_finished_at = 0
        self.inference_ms = 0
        self.analysis_jpeg = None
        self.encoded_sequence = -1
        self.encoded_jpeg = None
        self.objects = []
        self.analysis_at = self.detection_at = 0
        self.analysis_fps = 0
        self.yolo_error = None
        self.camera_error = None
        self.camera_state = 'DETENIDA'
        self.yolo_state = 'INACTIVO'
        self.enabled = os.getenv('MOTOSOS_YOLO_ENABLED', 'true').lower() == 'true'
        self.confidence = numero('YOLO_CONF', .5, .05, .99)
        self.max_fps = numero('MOTOSOS_YOLO_FPS', 3, .2, 10)
        self.width = int(numero('MOTOSOS_CAMERA_WIDTH', 640, 160, 1280))
        self.height = int(numero('MOTOSOS_CAMERA_HEIGHT', 480, 120, 960))
        self.jpeg_quality = int(numero('MOTOSOS_CAMERA_JPEG_QUALITY', 75, 40, 90))
        self.device = os.getenv('MOTOSOS_YOLO_DEVICE', 'cpu')

    def start(self):
        with self.lifecycle:
            if self.reader is not None and self.reader.is_alive():
                return self.status()
            self.stop_event.set()
            self.stop_event = threading.Event()
            with self.lock:
                self.raw = None
                self.objects = []
                self.capture_id = str(uuid4())
                self.frame_at = self.analysis_at = self.detection_at = 0
                self.analysis_finished_at = self.analysis_sequence = 0
                self.analysis_jpeg = self.encoded_jpeg = None
                self.encoded_sequence = -1
                self.frame_times.clear()
                self.analysis_times.clear()
                self.source_interval_ms = self.inference_ms = self.analysis_fps = 0
                self.camera_error = self.yolo_error = None
            self.camera_state = 'CONECTANDO'
            self.yolo_state = 'CARGANDO' if self.enabled else 'DESHABILITADO'
            self.reader = threading.Thread(target=self._read_loop, args=(self.stop_event,), daemon=True)
            self.analyzer = threading.Thread(target=self._analyze_loop, args=(self.stop_event,), daemon=True)
            self.reader.start()
            self.analyzer.start()
        return self.status()

    def stop(self):
        with self.lifecycle:
            self.stop_event.set()
            for worker in (self.reader, self.analyzer):
                if worker is not None:
                    worker.join(timeout=6)
            with self.lock:
                self.raw = None
                self.objects = []
                self.camera_state = 'DETENIDA'
                self.yolo_state = 'INACTIVO'
                self.analysis_fps = 0
                self.analysis_jpeg = self.encoded_jpeg = None
                self.frame_times.clear()
                self.analysis_times.clear()
        return self.status()

    def _read_loop(self, stop):
        while not stop.is_set():
            capture = None
            try:
                _, stream = obtener_urls_camara()
                if not stream:
                    raise ValueError('Sin URL de video')
                capture = cv2.VideoCapture(stream, cv2.CAP_FFMPEG, [
                    cv2.CAP_PROP_OPEN_TIMEOUT_MSEC, 4000,
                    cv2.CAP_PROP_READ_TIMEOUT_MSEC, 4000,
                ])
                if not capture.isOpened():
                    raise OSError('IP Webcam no entrego MJPEG')
                capture.set(cv2.CAP_PROP_BUFFERSIZE, 1)
                while not stop.is_set():
                    ok, frame = capture.read()
                    if not ok or frame is None:
                        raise OSError('Stream interrumpido')
                    if stop.is_set():
                        return
                    # Una sola ranura: nunca acumular fotogramas atrasados.
                    frame = cv2.resize(frame, (self.width, self.height))
                    received = time.monotonic()
                    with self.lock:
                        if self.frame_times:
                            self.source_interval_ms = (received - self.frame_times[-1]) * 1000
                        self.frame_times.append(received)
                        self._prune(self.frame_times, received)
                        self.raw = frame
                        self.frame_at = int(time.time() * 1000)
                        self.sequence += 1
                        self.camera_state = 'CONECTADA'
                        self.camera_error = None
            except (cv2.error, OSError, ValueError):
                if stop.is_set():
                    return
                detail = 'IP Webcam no entrega video. Revisa direccion, red y servidor del telefono.'
                try:
                    snapshot, _ = obtener_urls_camara()
                    status_url = snapshot.rsplit('/', 1)[0] + '/status.json'
                    with requests.Session() as session:
                        session.trust_env = False
                        state = session.get(status_url, timeout=(2, 2)).json()
                    if state.get('curvals', {}).get('video_acquisition') == 'off':
                        detail = 'IP Webcam responde, pero la camara del telefono no captura imagen. Revisa permisos y vista previa en el telefono.'
                except (requests.RequestException, ValueError, AttributeError):
                    pass
                if stop.is_set():
                    return
                with self.lock:
                    self.raw = None
                    self.objects = []
                    self.camera_state = 'DESCONECTADA'
                    self.analysis_fps = 0
                    self.analysis_jpeg = None
                    self.frame_times.clear()
                    self.analysis_times.clear()
                    self.camera_error = detail
                stop.wait(2)
            finally:
                if capture is not None:
                    capture.release()

    def _analyze_loop(self, stop):
        last_sequence = -1
        next_analysis = 0
        while not stop.wait(.02):
            if not self.enabled or time.monotonic() < next_analysis:
                continue
            with self.lock:
                raw, sequence = self.raw, self.sequence
                captured_at = self.frame_at
            if raw is None or sequence == last_sequence:
                continue
            last_sequence = sequence
            started = time.monotonic()
            try:
                frame = _rotar(raw)
                objects = detectar_objetos(frame, self.confidence, self.width, self.device)
                if stop.is_set():
                    return
                finished = time.monotonic()
                elapsed = max(.001, finished - started)
                # Las cajas se dibujan solamente sobre el fotograma inferido.
                annotated = frame.copy()
                for obj in objects:
                    _dibujar(annotated, obj['bbox'], '{} {:.0%}'.format(obj['descripcion'], obj['confianza']))
                ok, jpeg = cv2.imencode('.jpg', annotated, [cv2.IMWRITE_JPEG_QUALITY, self.jpeg_quality])
                with self.lock:
                    self.analysis_times.append(finished)
                    self._prune(self.analysis_times, finished)
                    self.objects = objects
                    self.analysis_at = captured_at
                    self.analysis_sequence = sequence
                    self.analysis_finished_at = int(time.time() * 1000)
                    self.inference_ms = round(elapsed * 1000, 1)
                    self.analysis_jpeg = base64.b64encode(jpeg).decode('ascii') if ok else None
                    if objects:
                        self.detection_at = captured_at
                    self.analysis_fps = self._fps(self.analysis_times)
                    self.yolo_state = 'ACTIVO'
                    self.yolo_error = None
                next_analysis = started + max(1 / self.max_fps, elapsed)
            except Exception as exc:
                if stop.is_set():
                    return
                logging.getLogger(__name__).error('YOLO no disponible: %s', type(exc).__name__)
                with self.lock:
                    self.objects = []
                    self.yolo_state = 'ERROR'
                    self.yolo_error = 'No se pudo cargar o ejecutar el modelo YOLO local.'
                    self.analysis_fps = 0
                    self.analysis_jpeg = None
                next_analysis = time.monotonic() + 10

    @staticmethod
    def _prune(times, now):
        # Conservar una muestra previa a la ventana para incluir pausas de IA.
        while len(times) > 1 and times[1] < now - 3:
            times.popleft()

    @staticmethod
    def _fps(times):
        if len(times) < 2:
            return 0
        now = time.monotonic()
        boundary = now - 3
        duration = now - max(times[0], boundary)
        count = len(times) - 1 if times[0] >= boundary else sum(t >= boundary for t in times)
        return round(count / duration, 2) if duration > 0 else 0

    def _status_locked(self):
        now = int(time.time() * 1000)
        self._prune(self.frame_times, time.monotonic())
        self._prune(self.analysis_times, time.monotonic())
        connected = self.raw is not None and now - self.frame_at <= 3000
        fresh_analysis = connected and self.yolo_state == 'ACTIVO' and now - self.analysis_at <= 1500
        return {
            'camera': self.camera_state if connected or self.camera_state != 'CONECTADA' else 'DESCONECTADA',
            'connected': connected, 'yolo': self.yolo_state if connected else 'INACTIVO',
            'yoloEnabled': self.enabled, 'error': self.yolo_error if connected else self.camera_error,
            'sourceFps': self._fps(self.frame_times) if connected else 0,
            'sourceIntervalMs': round(self.source_interval_ms, 1) if connected else None,
            'sequence': self.sequence,
            'captureId': self.capture_id,
            'analysisFps': self._fps(self.analysis_times) if fresh_analysis else 0,
            'objects': list(self.objects) if fresh_analysis else [],
            'objectCount': len(self.objects) if fresh_analysis else 0,
            'frameAt': self.frame_at or None,
            'frameAgeMs': max(0, now - self.frame_at) if connected else None,
            'analysisAt': self.analysis_at or None,
            'analysisSequence': self.analysis_sequence or None,
            'analysisFinishedAt': self.analysis_finished_at or None,
            'inferenceMs': self.inference_ms if fresh_analysis else None,
            'analysisAgeMs': max(0, now - self.analysis_at) if self.analysis_at else None,
            'analysisFresh': fresh_analysis,
            'lastDetectionAt': self.detection_at or None,
            'width': self.width, 'height': self.height,
        }

    def status(self):
        with self.lock:
            return self._status_locked()

    def frame(self):
        self.start()
        with self.lock:
            status = self._status_locked()
            if not status['connected']:
                return {**status, 'jpeg': None, 'analysisJpeg': None}
            raw = self.raw
            annotated = self.analysis_jpeg if status['analysisFresh'] else None
            encoded = self.encoded_jpeg if self.encoded_sequence == status['sequence'] else None
        if raw is None:
            return {**status, 'jpeg': None}
        frame = _rotar(raw)
        if encoded is None:
            ok, jpeg = cv2.imencode('.jpg', frame, [cv2.IMWRITE_JPEG_QUALITY, self.jpeg_quality])
            encoded = base64.b64encode(jpeg).decode('ascii') if ok else None
            with self.lock:
                self.encoded_sequence, self.encoded_jpeg = status['sequence'], encoded
        return {**status, 'width': frame.shape[1], 'height': frame.shape[0], 'jpeg': encoded, 'analysisJpeg': annotated}

    def _photo_frame(self):
        snapshot, _ = obtener_urls_camara()
        with requests.Session() as session:
            session.trust_env = False
            with session.get(snapshot, stream=True, timeout=(4, 6), allow_redirects=False) as response:
                if response.status_code != 200 or not response.headers.get('Content-Type', '').lower().startswith('image/jpeg'):
                    raise OSError('IP Webcam no entrego JPEG')
                payload = bytearray()
                deadline = time.monotonic() + 10
                for chunk in response.iter_content(65536):
                    if time.monotonic() > deadline:
                        raise TimeoutError('La captura excedio el tiempo limite')
                    payload.extend(chunk)
                    if len(payload) > 9_000_000:
                        raise ValueError('Imagen demasiado grande')
        raw = cv2.imdecode(np.frombuffer(payload, dtype=np.uint8), cv2.IMREAD_COLOR)
        if raw is None:
            raise ValueError('JPEG invalido')
        return raw

    def _video_frame(self):
        _, stream = obtener_urls_camara()
        capture = cv2.VideoCapture(stream, cv2.CAP_FFMPEG, [
            cv2.CAP_PROP_OPEN_TIMEOUT_MSEC, 4000, cv2.CAP_PROP_READ_TIMEOUT_MSEC, 4000,
        ])
        try:
            ok, raw = capture.read() if capture.isOpened() else (False, None)
            if not ok or raw is None:
                raise OSError('IP Webcam no entrego video')
            return raw
        finally:
            capture.release()

    def prepare(self):
        result = {'modelLoaded': False, 'snapshot': False, 'video': False}
        try:
            _load_yolo()
            result['modelLoaded'] = True
        except Exception as exc:
            result['modelError'] = type(exc).__name__
        for name, reader in [('snapshot', self._photo_frame), ('video', self._video_frame)]:
            try:
                reader()
                result[name] = True
            except Exception as exc:
                result[name + 'Error'] = type(exc).__name__
        return result

    def capture(self):
        with self.lock:
            raw = self.raw.copy() if self.raw is not None and time.time() * 1000 - self.frame_at < 3000 else None
            captured_at = self.frame_at
        if raw is None:
            try:
                raw = self._photo_frame()
            except (requests.RequestException, OSError, ValueError, cv2.error):
                raw = self._video_frame()
            captured_at = int(time.time() * 1000)
        with tempfile.TemporaryDirectory(prefix='motosos_capture_') as directory:
            original = Path(directory) / 'original.jpg'
            annotated = Path(directory) / 'anotada.jpg'
            if not cv2.imwrite(str(original), raw):
                raise OSError('No se pudo preparar la captura')
            analysis = analizar_imagen(original, annotated) if self.enabled else {'estado': 'DESHABILITADO'}
            analysis.pop('foto_anotada_local', None)
            return {
                'capturedAt': captured_at,
                'jpeg': base64.b64encode(original.read_bytes()).decode('ascii'),
                'annotated': base64.b64encode(annotated.read_bytes()).decode('ascii') if annotated.is_file() else None,
                'analysis': analysis,
            }


def main():
    protocol = sys.stdout
    sys.stdout = sys.stderr  # Ultralytics/OCR no pueden contaminar el protocolo JSON.
    runtime = CameraRuntime()
    output_lock = threading.Lock()
    captures = ThreadPoolExecutor(max_workers=1)

    def respond(request):
        try:
            action = request['action']
            if action not in ('start', 'stop', 'frame', 'status', 'capture', 'prepare'):
                raise ValueError('Accion no permitida')
            result = getattr(runtime, action)()
            response = {'id': request['id'], 'result': result}
        except Exception as exc:
            response = {'id': request.get('id'), 'error': type(exc).__name__}
        with output_lock:
            protocol.write(json.dumps(response, allow_nan=False, separators=(',', ':')) + '\n')
            protocol.flush()

    try:
        for line in sys.stdin:
            if len(line) > 8192:
                continue
            try:
                request = json.loads(line)
                if request.get('action') == 'capture':
                    captures.submit(respond, request)
                else:
                    respond(request)
            except (ValueError, TypeError, KeyError):
                continue
    finally:
        runtime.stop()
        captures.shutdown(wait=True, cancel_futures=True)


if __name__ == '__main__':
    main()
