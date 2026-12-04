# PROYECTO: MotoSOS
# MATERIA: Sistemas Programables
# INTEGRANTES:
# Alan Mauricio Martínez Coronado — 23240005
# Emmanuel Alejandro García Silva — 23240007
# Cristobal Guerrero Fernandez — 23240014
# OBJETIVO: Implementar diagnostico camara en Servidor\servidor.
"""Prueba local de OpenCV/YOLO; no inicia MQTT, Firebase ni Telegram."""
import argparse
import json
import time

import cv2
import numpy as np

from servidor.configuracion import EVIDENCE_DIR, obtener_urls_camara


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--yolo', action='store_true', help='Analizar el primer fotograma con los pesos locales')
    parser.add_argument('--solo-yolo', action='store_true', help='Comprobar el modelo en una imagen sintética; no verifica la cámara')
    args = parser.parse_args()
    report = {'origen': 'SINTETICO' if args.solo_yolo else 'CAMARA_IP', 'video': False, 'foto': False}
    frame = np.zeros((240, 320, 3), dtype=np.uint8) if args.solo_yolo else None
    if not args.solo_yolo:
        _, stream = obtener_urls_camara()
        capture = None
        try:
            capture = cv2.VideoCapture(stream, cv2.CAP_FFMPEG, [
                cv2.CAP_PROP_OPEN_TIMEOUT_MSEC, 4000,
                cv2.CAP_PROP_READ_TIMEOUT_MSEC, 4000,
            ])
            count = 0
            if capture.isOpened():
                for _ in range(3):
                    ok, candidate = capture.read()
                    if not ok or candidate is None:
                        break
                    frame = candidate
                    count += 1
            report['video'] = count >= 3
            report['fotogramas_recibidos'] = count
            if frame is not None:
                report['dimensiones'] = list(frame.shape)
        except (cv2.error, OSError):
            report['video_error'] = 'No se pudo leer el stream dentro del tiempo limite'
        finally:
            if capture is not None:
                capture.release()
        # Reutiliza exactamente la captura del sistema de emergencias; no registra un evento.
        from servidor.emergency_notifier import capturar_foto
        EVIDENCE_DIR.mkdir(exist_ok=True)
        report['foto'] = capturar_foto(EVIDENCE_DIR / ('diagnostico_camara_%d.jpg' % time.time())) is not None
    if args.yolo or args.solo_yolo:
        if frame is None:
            report['yolo'] = 'PENDIENTE_SIN_FOTOGRAMA_REAL'
        else:
            from servidor.ia.vision_ia import detectar_objetos, _rotar
            started = time.monotonic()
            objects = detectar_objetos(_rotar(cv2.resize(frame, (640, 480))), resolucion=640)
            report['yolo'] = 'OK'
            report['detecciones'] = len(objects)
            report['objetos'] = objects
            report['inferencia_seg'] = round(time.monotonic() - started, 3)
    print(json.dumps(report, ensure_ascii=False))
    return 0 if args.solo_yolo or (report['video'] and report['foto']) else 1


if __name__ == '__main__':
    raise SystemExit(main())
