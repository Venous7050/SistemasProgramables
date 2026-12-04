# PROYECTO: MotoSOS
# MATERIA: Sistemas Programables
# INTEGRANTES:
# Alan Mauricio Martínez Coronado — 23240005
# Emmanuel Alejandro García Silva — 23240007
# Cristobal Guerrero Fernandez — 23240014
# OBJETIVO: Centralizar rutas y variables de entorno del servidor Python.
"""Configuración compartida; no contiene credenciales ni valores privados."""

from __future__ import annotations

import os
from pathlib import Path

from dotenv import load_dotenv, dotenv_values
from urllib.parse import urlsplit

REPO_ROOT = Path(__file__).resolve().parents[1]
# Distinguir overrides reales del proceso de valores inyectados por load_dotenv.
_CAMERA_EXTERNAL_ENV = {k: os.environ[k] for k in (
    'CAMERA_BASE_URL', 'CAMERA_SNAPSHOT_URL', 'CAMERA_STREAM_URL',
) if k in os.environ}
load_dotenv(REPO_ROOT / ".env")

DATABASE_URL = os.getenv(
    "FIREBASE_DATABASE_URL",
    "https://moto-sos-7b12e-default-rtdb.firebaseio.com",
).strip()
MQTT_BROKER = os.getenv("MQTT_BROKER", "broker.hivemq.com").strip()
MQTT_PORT = int(os.getenv("MQTT_PORT", "1883"))
MQTT_KEEPALIVE = int(os.getenv("MQTT_KEEPALIVE", "60"))

_credentials_path = os.getenv(
    "FIREBASE_CREDENTIALS", "secrets/serviceAccountKey.json"
).strip()
CREDENTIALS = Path(_credentials_path)
if not CREDENTIALS.is_absolute():
    CREDENTIALS = REPO_ROOT / CREDENTIALS

EVIDENCE_DIR = REPO_ROOT / "evidencias"
YOLO_DEFAULT_MODEL = REPO_ROOT / "yolov8n.pt"


def obtener_urls_camara():
    """Releer sólo la configuración de cámara para recuperarse tras editar .env.

    CAMERA_BASE_URL es la fuente preferida; se admiten las dos variables
    antiguas sólo cuando no existe una base. Los overrides del servicio
    tienen prioridad y requieren actualizar el entorno de dicho servicio.
    """
    valores = {**dotenv_values(REPO_ROOT / '.env'), **_CAMERA_EXTERNAL_ENV}
    base = (valores.get('CAMERA_BASE_URL') or '').strip().rstrip('/')
    if base:
        partes = urlsplit(base)
        if (partes.scheme not in ('http', 'https') or not partes.hostname
                or partes.username or partes.password or partes.query or partes.fragment
                or partes.path not in ('', '/')):
            raise ValueError('CAMERA_BASE_URL debe contener sólo origen HTTP(S), sin credenciales ni ruta')
        return base + '/shot.jpg', base + '/video'
    return tuple((valores.get(k) or '').strip() for k in (
        'CAMERA_SNAPSHOT_URL', 'CAMERA_STREAM_URL'))
