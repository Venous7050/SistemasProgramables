# PROYECTO: MotoSOS
# MATERIA: Sistemas Programables
# INTEGRANTES:
# Alan Mauricio Martínez Coronado — 23240005
# Emmanuel Alejandro García Silva — 23240007
# Cristobal Guerrero Fernandez — 23240014
# OBJETIVO: Implementar startup probe en Servidor\servidor.
"""Comprobaciones de arranque sin comandos MQTT ni notificaciones."""
import argparse
import importlib.util
import json
from pathlib import Path
import sys
import time


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--firebase', action='store_true')
    args = parser.parse_args()
    root = Path(__file__).resolve().parents[1]
    result = {'python': sys.version.split()[0], 'venv': sys.prefix != sys.base_prefix,
              'env': (root / '.env').is_file(), 'missing': []}
    for name in ('firebase_admin', 'paho', 'requests', 'dotenv', 'cv2', 'ultralytics', 'easyocr', 'numpy', 'torch'):
        if importlib.util.find_spec(name) is None:
            result['missing'].append(name)
    if args.firebase:
        try:
            import firebase_admin
            from firebase_admin import credentials, db
            from servidor.configuracion import CREDENTIALS, DATABASE_URL, obtener_urls_camara
            result['credentials'] = CREDENTIALS.is_file()
            result['camera'] = obtener_urls_camara()[0].rsplit('/', 1)[0]
            app = firebase_admin.initialize_app(credentials.Certificate(str(CREDENTIALS)), {'databaseURL': DATABASE_URL, 'httpTimeout': 8})
            db.reference('moto_sos/vistas/meta', app=app).get()
            result['firebase'] = True
            result['telemetryAt'] = db.reference('moto_sos/vistas/telemetria/ultima_actualizacion', app=app).get()
        except Exception as exc:
            result.update(firebase=False, firebaseError=type(exc).__name__)
        try:
            import requests
            from servidor.configuracion import obtener_urls_camara
            import cv2
            import numpy as np
            with requests.get(obtener_urls_camara()[0], stream=True, timeout=(2, 3), allow_redirects=False) as response:
                response.raise_for_status()
                payload = bytearray()
                deadline = time.monotonic() + 5
                for chunk in response.iter_content(65536):
                    if time.monotonic() > deadline:
                        raise TimeoutError('Tiempo de comprobacion de camara agotado')
                    payload.extend(chunk)
                    if len(payload) > 9_000_000:
                        raise ValueError('Imagen demasiado grande')
                result['cameraAvailable'] = cv2.imdecode(np.frombuffer(payload, dtype=np.uint8), cv2.IMREAD_COLOR) is not None
        except Exception as exc:
            result.update(cameraAvailable=False, cameraError=type(exc).__name__)
    print(json.dumps(result))


if __name__ == '__main__':
    main()
