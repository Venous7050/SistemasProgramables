# PROYECTO: MotoSOS
# MATERIA: Sistemas Programables
# INTEGRANTES:
# Alan Mauricio Martínez Coronado — 23240005
# Emmanuel Alejandro García Silva — 23240007
# Cristobal Guerrero Fernandez — 23240014
# OBJETIVO: Registrar emergencias y notificar por Telegram con evidencia e IA.
"""Moto-SOS: MQTT -> foto IP -> Telegram + historial Firebase.

Se ejecuta JUNTO a servidor.mqtt_bridge y servidor.firebase_commands.
No reemplaza la telemetria ni el control remoto ya probados.

PRUEBAS:
  python -m servidor.emergency_notifier --probar-camara
  python -m servidor.emergency_notifier --simulacro
  python -m servidor.emergency_notifier

NO es un servicio de emergencias certificado ni garantizado.
"""

from __future__ import annotations

import argparse
import logging
import math
import os
import queue
import threading
import time
import uuid
from datetime import datetime
from pathlib import Path
from zoneinfo import ZoneInfo

import cv2
import firebase_admin
import paho.mqtt.client as mqtt
import requests
from firebase_admin import credentials, db, storage
from servidor.configuracion import (
    CREDENTIALS,
    DATABASE_URL,
    EVIDENCE_DIR,
    MQTT_BROKER,
    MQTT_KEEPALIVE,
    MQTT_PORT,
    obtener_urls_camara,
)
from servidor.ia.vision_ia import analizar_imagen, resumen_ia
TOPIC_EMERGENCY = "motosos/emergencia/confirmada"
TOPIC_ALERT = "motosos/alerta"

TELEGRAM_TOKEN = os.getenv("TELEGRAM_TOKEN", "").strip()
TELEGRAM_CHAT_ID = os.getenv("TELEGRAM_CHAT_ID", "").strip()
FIREBASE_STORAGE_BUCKET = os.getenv("FIREBASE_STORAGE_BUCKET", "").strip()
TZ_NAME = os.getenv("MOTOSOS_TZ", "America/Mexico_City").strip()

DEDUPE_SECONDS = 12  # Mitiga repeticion inmediata; NO sustituye un ID desde el ESP32.
QUEUE = queue.Queue(maxsize=30)
STOP = threading.Event()
LAST_EMERGENCY = 0.0
LAST_LOCK = threading.Lock()
MQTT_CONNECTED = threading.Event()
MQTT_SUBSCRIBED = threading.Event()

LOG = logging.getLogger("MotoSOS")


def validar_configuracion() -> None:
    if not CREDENTIALS.is_file():
        raise FileNotFoundError(
            "Falta secrets/serviceAccountKey.json en Servidor."
        )
    if not TELEGRAM_TOKEN or not TELEGRAM_CHAT_ID:
        raise ValueError("Configura TELEGRAM_TOKEN y TELEGRAM_CHAT_ID en .env")


def inicializar_firebase() -> None:
    try:
        firebase_admin.get_app()
    except ValueError:
        options = {"databaseURL": DATABASE_URL, "httpTimeout": 12}
        if FIREBASE_STORAGE_BUCKET:
            options["storageBucket"] = FIREBASE_STORAGE_BUCKET
        firebase_admin.initialize_app(credentials.Certificate(str(CREDENTIALS)), options)


def _validar_coordenadas(telemetria: dict):
    try:
        lat = float(telemetria["latitud"])
        lon = float(telemetria["longitud"])
        if (
            math.isfinite(lat)
            and math.isfinite(lon)
            and -90 <= lat <= 90
            and -180 <= lon <= 180
        ):
            return lat, lon
    except (ValueError, TypeError, KeyError):
        pass
    return None


def construir_mensaje(telemetria: dict, fecha: datetime, simulacro: bool,
                      ultimo_valido: dict | None = None):
    """Prioriza GPS reciente; luego ultima posicion marcada con fecha/antiguedad.

    Nunca presentaremos coordenadas guardadas como posicion actual sin verificacion.
    """
    estado = telemetria.get("gps_estado") or {}
    if not isinstance(estado, dict):
        estado = {}

    ahora_ms = int(fecha.timestamp() * 1000)
    coord = _validar_coordenadas(telemetria)
    confirmado = telemetria.get("gps_ultima_confirmacion")
    if not confirmado:
        confirmado = telemetria.get("ultima_actualizacion")
    try:
        edad = max(0, (ahora_ms - int(confirmado)) / 1000)
    except (ValueError, TypeError):
        edad = None
    disponible = bool(telemetria.get("gps_disponible", bool(coord)))
    if estado and estado.get("fix") is False:
        disponible = False
    actual = bool(coord and disponible and edad is not None and edad <= 40)
    tipo = "GPS_ACTUAL" if actual else "SIN_GPS"

    nombre = "SIMULACRO - NO ES UNA EMERGENCIA" if simulacro else "MOTO-SOS: ACCIDENTE CONFIRMADO"
    lineas = [
        f"🚨 {nombre}",
        f"Fecha y hora de confirmación: {fecha:%d/%m/%Y %H:%M:%S}",
        f"Zona horaria: {TZ_NAME}",
    ]
    punto = coord if actual else None
    edad_posicion = edad if actual else None
    if actual:
        lineas.append("Ubicación: GPS reportado recientemente por el casco")
    else:
        candidato = ultimo_valido if isinstance(ultimo_valido, dict) else {}
        coord_anterior = _validar_coordenadas(candidato)
        try:
            edad_antigua = max(0, (ahora_ms - int(candidato.get("timestamp"))) / 1000)
        except (ValueError, TypeError):
            edad_antigua = None
        # Por defecto, usar datos historicos de no mas de 30 minutos.
        max_edad = int(os.getenv("MOTOSOS_MAX_ULTIMA_UBICACION_SEG", "1800"))
        if coord_anterior and edad_antigua is not None and edad_antigua <= max_edad:
            punto = coord_anterior
            edad_posicion = edad_antigua
            tipo = "ULTIMA_CONOCIDA"
            lineas.append(
                "⚠️ GPS actual SIN SEÑAL. Última ubicación conocida "
                f"(hace {int(edad_antigua)} segundos; NO confirma sitio del accidente):"
            )
        else:
            lineas.append("⚠️ Ubicación NO disponible. Solicitar ubicación por teléfono.")

    if punto:
        lat, lon = punto
        lineas.append(f"Coordenadas: {lat:.6f}, {lon:.6f}")
        lineas.append(f"Google Maps: https://www.google.com/maps?q={lat:.6f},{lon:.6f}")
    if estado:
        sat = estado.get("satelites")
        hdop = estado.get("hdop")
        lineas.append(
            f"GPS: {estado.get('estado', 'DESCONOCIDO')} | "
            f"satélites: {sat if sat is not None else 'N/D'} | "
            f"HDOP: {hdop if hdop is not None else 'N/D'}"
        )
    fuerza = telemetria.get("fuerza_g")
    temperatura = telemetria.get("temperatura")
    bpm = telemetria.get("bpm")
    lineas.append(f"Fuerza G reportada: {fuerza if fuerza is not None else 'sin dato'}")
    lineas.append(f"Temperatura del casco: {temperatura if temperatura is not None else 'sin dato'} °C")
    lineas.append(f"Pulso (BPM): {bpm if bpm not in (None, 0, '0') else 'sin lectura válida'}")
    lineas.append("Aviso automático; confirmar situación y ubicación antes de actuar")
    return "\n".join(lineas), punto, edad_posicion, tipo


def capturar_foto(destino: Path) -> Path | None:
    """Usa /shot.jpg preferentemente; /video MJPEG como respaldo."""
    destino.parent.mkdir(parents=True, exist_ok=True)
    try:
        snapshot_url, stream_url = obtener_urls_camara()
    except (ValueError, OSError):
        LOG.warning('Configuracion de camara no valida; revisar CAMERA_BASE_URL')
        return None
    if snapshot_url:
        try:
            respuesta = requests.get(
                snapshot_url, timeout=(4, 7),
                headers={"Accept": "image/jpeg,image/*"},
            )
            respuesta.raise_for_status()
            if len(respuesta.content) > 9_000_000:
                raise ValueError("La imagen supera 9 MB")
            # Validar que la respuesta sea realmente una imagen.
            import numpy as np
            imagen = cv2.imdecode(
                np.frombuffer(respuesta.content, dtype=np.uint8), cv2.IMREAD_COLOR
            )
            if imagen is None:
                raise ValueError("La URL no devolvio una foto valida")
            if not cv2.imwrite(str(destino), imagen):
                raise OSError("No se pudo guardar el JPEG")
            LOG.info("Foto obtenida del endpoint de instantanea")
            return destino
        except (requests.RequestException, ValueError, OSError) as exc:
            LOG.warning("Camara /shot.jpg no disponible: %s", exc)

    if stream_url:
        captura = None
        try:
            opciones = [
                cv2.CAP_PROP_OPEN_TIMEOUT_MSEC, 5000,
                cv2.CAP_PROP_READ_TIMEOUT_MSEC, 5000,
            ]
            captura = cv2.VideoCapture(
                stream_url, cv2.CAP_FFMPEG, opciones
            )
            if not captura.isOpened():
                raise OSError("No se pudo abrir el stream /video")
            ok, frame = captura.read()
            if not ok or frame is None:
                raise OSError("No llego un fotograma del stream")
            if not cv2.imwrite(str(destino), frame):
                raise OSError("No se pudo guardar el fotograma")
            LOG.info("Foto capturada desde stream /video")
            return destino
        except (cv2.error, OSError, TypeError) as exc:
            LOG.warning("Camara /video no disponible: %s", exc)
        finally:
            if captura is not None:
                captura.release()
    return None


def almacenar_foto_storage(foto: Path, event_id: str) -> dict:
    """Storage en la nube o respaldo privado local en Servidor/evidencias."""
    object_path = f"moto_sos/evidencias/{event_id}.jpg"
    if not FIREBASE_STORAGE_BUCKET:
        if foto is not None and foto.is_file():
            return {
                "estado": "GUARDADO",
                "origen": "LOCAL_PRIVADO",
                "ruta": object_path,
                "archivo_local": foto.name,
            }
        return {"estado": "NO_CONFIGURADO"}
    try:
        blob = storage.bucket().blob(object_path)
        blob.upload_from_filename(str(foto), content_type="image/jpeg")
        LOG.info("Foto almacenada en Cloud Storage: %s", object_path)
        return {
            "estado": "GUARDADO",
            "origen": "CLOUD_STORAGE",
            "bucket": FIREBASE_STORAGE_BUCKET,
            "ruta": object_path,
        }
    except Exception as exc:
        LOG.exception("No se pudo subir foto a Cloud Storage")
        if foto is not None and foto.is_file():
            return {
                "estado": "GUARDADO",
                "origen": "LOCAL_PRIVADO",
                "ruta": object_path,
                "archivo_local": foto.name,
                "detalle_cloud": str(exc)[:200],
            }
        return {"estado": "ERROR", "detalle": str(exc)[:200]}


def _telegram_post(method: str, *, data: dict, photo: Path | None = None) -> dict:
    url = f"https://api.telegram.org/bot{TELEGRAM_TOKEN}/{method}"
    if photo:
        with photo.open("rb") as archivo:
            respuesta = requests.post(
                url, data=data, files={"photo": (photo.name, archivo, "image/jpeg")},
                timeout=(5, 25),
            )
    else:
        respuesta = requests.post(url, data=data, timeout=(5, 15))
    respuesta.raise_for_status()
    contenido = respuesta.json()
    if not contenido.get("ok"):
        raise RuntimeError(contenido.get("description", "Error Telegram desconocido"))
    return contenido["result"]


def notificar_texto_telegram(mensaje: str) -> dict:
    """El texto con GPS sale primero, para no depender de la cámara."""
    try:
        respuesta = _telegram_post(
            "sendMessage",
            data={"chat_id": TELEGRAM_CHAT_ID, "text": mensaje[:4096]},
        )
        return {"estado": "ENVIADO", "message_id": respuesta.get("message_id")}
    except Exception as exc:
        LOG.error("Telegram aviso inicial: %s", exc)
        return {"estado": "ERROR", "detalle": str(exc)[:200]}


def notificar_foto_telegram(foto: Path, mensaje: str) -> dict:
    try:
        respuesta = _telegram_post(
            "sendPhoto",
            data={"chat_id": TELEGRAM_CHAT_ID, "caption": mensaje[:1024]},
            photo=foto,
        )
        return {"estado": "ENVIADA", "message_id": respuesta.get("message_id")}
    except Exception as exc:
        LOG.error("Telegram envio de foto: %s", exc)
        return {"estado": "ERROR", "detalle": str(exc)[:200]}


def construir_registro_accidente(
    telemetria: dict,
    fecha: datetime,
    simulacro: bool,
    ultima_valida: dict | None = None,
) -> tuple[dict, str]:
    """Genera el registro Firebase sin realizar I/O ni llamadas externas."""
    mensaje, coordenadas, edad_gps, tipo_ubicacion = construir_mensaje(
        telemetria, fecha, simulacro, ultima_valida
    )
    datos = {
        "timestamp": int(fecha.timestamp() * 1000),
        "fecha_hora_local": fecha.isoformat(),
        "tipo": "SIMULACRO" if simulacro else "EMERGENCIA_CONFIRMADA",
        "estado": "PROCESANDO",
        "fuerza_g_reportada": telemetria.get("fuerza_g"),
        "temperatura": telemetria.get("temperatura"),
        "bpm": telemetria.get("bpm"),
        "latitud": coordenadas[0] if coordenadas else None,
        "longitud": coordenadas[1] if coordenadas else None,
        "edad_ubicacion_seg": round(edad_gps, 1) if edad_gps is not None else None,
        "gps_estado": telemetria.get("gps_estado"),
        "ubicacion_tipo": tipo_ubicacion,
        "mensaje_telegram": mensaje,
        "foto_local": None,
        "foto_anotada_local": None,
        "analisis_ia": {"estado": "PENDIENTE"},
        "foto_storage": {"estado": "PENDIENTE"},
        "telegram": {
            "mensaje": {"estado": "PENDIENTE"},
            "foto": {"estado": "PENDIENTE"},
        },
    }
    return datos, mensaje


def registrar_accidente(fecha: datetime, simulacro: bool = False) -> None:
    """Mensaje de alerta primero, foto despues. El historial no bloquea Telegram."""
    historico = db.reference("moto_sos/historico_accidentes")
    evento = historico.push()
    event_id = evento.key
    try:
        telemetria = db.reference("moto_sos/telemetria_actual").get() or {}
        if not isinstance(telemetria, dict):
            telemetria = {}
    except Exception:
        LOG.exception("No se pudo leer telemetria Firebase")
        telemetria = {}

    try:
        ultima_valida = db.reference("moto_sos/ubicacion_ultima_valida").get() or {}
    except Exception:
        LOG.exception("No se pudo leer ultima ubicacion GPS valida")
        ultima_valida = {}

    datos, mensaje = construir_registro_accidente(
        telemetria, fecha, simulacro, ultima_valida
    )
    tipo = datos["tipo"]

    def actualizar_seguro(nuevos: dict) -> None:
        try:
            evento.update(nuevos)
        except Exception:
            LOG.exception("No se pudo actualizar historial Firebase")

    try:
        evento.set(datos)
        if not simulacro:
            ahora_conf = int(time.time() * 1000)
            db.reference("moto_sos/telemetria_actual").update({
                "estado_alerta": "EMERGENCIA_CONFIRMADA",
                "estado_emergencia": "CONFIRMADA",
                "emergencia_confirmada": True,
                "prealerta_expira_en": 0,
                "tiempo_restante_ms": 0,
                "ultima_actualizacion": ahora_conf,
            })
        LOG.warning("Evento registrado: %s (%s)", event_id, tipo)
    except Exception:
        LOG.exception("Firebase no disponible; se intentara Telegram igualmente")

    # PRIORIDAD: texto inmediato con ubicacion y hora, sin esperar camara.
    resultado_texto = notificar_texto_telegram(mensaje)
    try:
        evento.child("telegram").child("mensaje").set(resultado_texto)
    except Exception:
        LOG.exception("No se pudo registrar confirmacion de Telegram")
    LOG.info("Telegram aviso: %s", resultado_texto["estado"])

    # Evidencia visual: si la camara no responde el aviso ya se envio.
    foto = capturar_foto(EVIDENCE_DIR / f"{event_id}.jpg")
    if foto:
        actualizar_seguro({"foto_local": foto.name})
        foto_telegram = foto
        texto_ia = "IA no disponible; revisar imagen manualmente."
        try:
            archivo_anotado = EVIDENCE_DIR / f"{event_id}_analizada.jpg"
            ia = analizar_imagen(foto, archivo_anotado)
            texto_ia = resumen_ia(ia)
            if ia.get("foto_anotada_local"):
                foto_telegram = archivo_anotado
            actualizar_seguro({
                "analisis_ia": ia,
                "foto_anotada_local": ia.get("foto_anotada_local"),
            })
            LOG.info("Analisis IA: %s | %s vehiculos | %s placas candidatas",
                     ia["estado"], sum(ia["vehiculos"].values()), len(ia["placas_candidatas"]))
        except Exception as exc:
            LOG.exception("IA fallo; se enviara la foto original")
            texto_ia = "No se pudo ejecutar IA; verifique foto original."
            actualizar_seguro({"analisis_ia": {
                "estado": "ERROR", "detalle": f"{type(exc).__name__}: {str(exc)[:160]}"
            }})
        # Enviar datos completos en el primer texto; imagen anotada + IA en segundo.
        pie_de_foto = (
            ("SIMULACRO - NO ES UNA EMERGENCIA\n" if simulacro else "ACCIDENTE CONFIRMADO\n")
            + f"Evento: {event_id}\n"
            + texto_ia
        )
        resultado_foto = notificar_foto_telegram(foto_telegram, pie_de_foto)
        # Se conserva el original sin anotaciones en Storage cuando esta habilitado.
        resultado_storage = almacenar_foto_storage(foto, event_id)
    else:
        LOG.warning("Sin foto disponible; el aviso de texto no depende de la camara")
        actualizar_seguro({"analisis_ia": {"estado": "SIN_FOTO"}})
        resultado_foto = {"estado": "SIN_FOTO"}
        resultado_storage = {"estado": "SIN_FOTO"}

    estado_final = (
        "NOTIFICADO"
        if resultado_texto["estado"] == "ENVIADO" or resultado_foto["estado"] == "ENVIADA"
        else "NOTIFICACION_FALLIDA"
    )
    try:
        evento.child("telegram").child("foto").set(resultado_foto)
    except Exception:
        LOG.exception("No se pudo registrar estado de foto Telegram")
    actualizar_seguro({
        "foto_storage": resultado_storage,
        "estado": estado_final,
    })
    if not simulacro and estado_final == "NOTIFICADO":
        try:
            ahora_not = int(time.time() * 1000)
            cambios_not = {
                "estado_emergencia": "NOTIFICADA",
                "ultimo_incidente_notificado": event_id,
                "ultima_actualizacion": ahora_not,
            }
            db.reference("moto_sos/telemetria_actual").update(cambios_not)
            db.reference("moto_sos/vistas/telemetria").update(cambios_not)
        except Exception:
            LOG.exception("No se pudo actualizar estado NOTIFICADA en telemetria_actual")
    try:
        registro_final = evento.get() or {
            **datos,
            "foto_local": foto.name if foto is not None else None,
            "foto_storage": resultado_storage,
            "estado": estado_final,
        }
        proyectar_evento_vistas(event_id, registro_final)
    except Exception:
        LOG.exception("No se pudo proyectar evento en moto_sos/vistas")
    LOG.info("Telegram foto: %s | Estado evento: %s", resultado_foto["estado"], estado_final)


def proyectar_evento_vistas(event_id: str, registro: dict) -> None:
    """Sincroniza moto_sos/vistas para que usuarios con permisos granulares vean el incidente."""
    if not isinstance(registro, dict) or not event_id:
        return
    base = {
        k: registro.get(k)
        for k in (
            "timestamp", "fecha_hora_local", "tipo", "estado",
            "fuerza_g_reportada", "temperatura", "bpm",
        )
        if registro.get(k) is not None
    }
    ubicacion = {
        k: registro.get(k)
        for k in (
            "timestamp", "latitud", "longitud",
            "ubicacion_tipo", "edad_ubicacion_seg", "gps_estado",
        )
        if registro.get(k) is not None
    }
    analisis = None
    if isinstance(registro.get("analisis_ia"), dict):
        analisis = {
            "timestamp": registro.get("timestamp", 0),
            "tipo": registro.get("tipo", "DESCONOCIDO"),
            "analisis_ia": registro["analisis_ia"],
        }
    foto_vista = None
    if isinstance(registro.get("foto_storage"), dict):
        foto_vista = {
            "timestamp": registro.get("timestamp", 0),
            "tipo": registro.get("tipo", "DESCONOCIDO"),
            "foto_storage": registro["foto_storage"],
            "foto_local": registro.get("foto_local"),
            "foto_anotada_local": registro.get("foto_anotada_local"),
        }
    activo = (
        {**base, "id": event_id}
        if registro.get("tipo") == "EMERGENCIA_CONFIRMADA"
        else None
    )
    actualizaciones = {
        f"emergencias/{event_id}": base,
        f"ubicaciones_eventos/{event_id}": ubicacion,
        f"analisis/{event_id}": analisis,
        f"fotografias/{event_id}": foto_vista,
        f"incidentes_activos/{event_id}": activo,
    }
    if (
        isinstance(registro.get("foto_storage"), dict)
        and registro["foto_storage"].get("estado") == "GUARDADO"
    ):
        actualizaciones["ultima_fotografia"] = {
            "id": event_id,
            "timestamp": registro.get("timestamp", 0),
            "fecha_hora_local": registro.get("fecha_hora_local"),
            "tipo": registro.get("tipo"),
            "estado": registro.get("estado"),
            "ubicacion_tipo": registro.get("ubicacion_tipo"),
            "analisis_ia": registro.get("analisis_ia"),
            "foto_storage": registro.get("foto_storage"),
            "foto_local": registro.get("foto_local"),
            "foto_anotada_local": registro.get("foto_anotada_local"),
        }
    db.reference("moto_sos/vistas").update(actualizaciones)


def procesar_estado(mensaje: str) -> None:
    ahora_ms = int(time.time() * 1000)
    if mensaje == "IMPACTO_DETECTADO":
        cambios = {
            "estado_alerta": "ALERTA_PENDIENTE",
            "estado_emergencia": "PREALERTA",
            "emergencia_confirmada": False,
            "prealerta_inicio_ms": ahora_ms,
            "prealerta_expira_en": ahora_ms + 5000,
            "ultima_actualizacion": ahora_ms,
        }
    elif mensaje.startswith("FALSA ALARMA"):
        cambios = {
            "estado_alerta": "FALSA_ALARMA",
            "estado_emergencia": "CANCELADA",
            "emergencia_confirmada": False,
            "prealerta_expira_en": 0,
            "tiempo_restante_ms": 0,
            "ultima_actualizacion": ahora_ms,
        }
    else:
        return
    db.reference("moto_sos/telemetria_actual").update(cambios)
    try:
        db.reference("moto_sos/vistas/telemetria").update(cambios)
    except Exception:
        pass
    LOG.info("Alerta -> Firebase: %s (%s)", cambios["estado_alerta"], cambios["estado_emergencia"])


def trabajador() -> None:
    while not STOP.is_set():
        try:
            clase, valor = QUEUE.get(timeout=0.5)
        except queue.Empty:
            continue
        try:
            if clase == "emergencia":
                registrar_accidente(valor, simulacro=False)
            elif clase == "estado":
                procesar_estado(valor)
        except Exception:
            LOG.exception("Error procesando evento; MQTT seguira escuchando")
        finally:
            QUEUE.task_done()


def on_connect(client, userdata, flags, reason_code, properties):
    MQTT_SUBSCRIBED.clear()
    if reason_code.is_failure:
        MQTT_CONNECTED.clear()
        LOG.error("Error MQTT: %s", reason_code)
        return
    client.subscribe([(TOPIC_EMERGENCY, 0), (TOPIC_ALERT, 0)])
    MQTT_CONNECTED.set()
    LOG.info("Conectado y suscrito a emergencias y alertas")


def on_disconnect(client, userdata, flags, reason_code, properties):
    MQTT_CONNECTED.clear()
    MQTT_SUBSCRIBED.clear()
    LOG.warning('MQTT desconectado: %s', reason_code)


def on_subscribe(client, userdata, mid, reason_codes, properties):
    if reason_codes and all(not code.is_failure for code in reason_codes):
        MQTT_SUBSCRIBED.set()


def on_message(client, userdata, msg):
    global LAST_EMERGENCY
    texto = msg.payload.decode("utf-8", errors="replace").strip()
    if msg.topic == TOPIC_EMERGENCY:
        if "EMERGENCIA REAL" not in texto:
            return
        ahora = time.monotonic()
        with LAST_LOCK:
            if ahora - LAST_EMERGENCY < DEDUPE_SECONDS:
                LOG.warning("Emergencia repetida dentro de %ss; ignorada", DEDUPE_SECONDS)
                return
            LAST_EMERGENCY = ahora
        item = ("emergencia", datetime.now(ZoneInfo(TZ_NAME)))
    elif msg.topic == TOPIC_ALERT:
        item = ("estado", texto)
    else:
        return
    try:
        QUEUE.put_nowait(item)
    except queue.Full:
        LOG.error("Cola de eventos llena, no se proceso %s", msg.topic)


def main():
    parser = argparse.ArgumentParser(description="Notificador Moto-SOS")
    parser.add_argument("--probar-camara", action="store_true", help="No publica en Firebase ni en Telegram")
    parser.add_argument("--simulacro", action="store_true", help="Crea evento de prueba y envia Telegram marcado como simulacro")
    parser.add_argument("--probar-ia", action="store_true", help="Ejecuta YOLO+OCR localmente sin Firebase ni Telegram")
    parser.add_argument("--imagen", type=Path, help="Imagen local para --probar-ia (si se omite, usa camara IP)")
    args = parser.parse_args()
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")

    if args.probar_camara:
        archivo = capturar_foto(EVIDENCE_DIR / f"prueba_camara_{int(time.time())}.jpg")
        print("Foto guardada:" if archivo else "No se pudo capturar foto:", archivo or "verifica las URL y la red")
        return

    if args.probar_ia:
        if args.imagen:
            foto = args.imagen
            if not foto.is_file():
                raise FileNotFoundError(f"No se encontro imagen: {foto}")
        else:
            foto = capturar_foto(EVIDENCE_DIR / f"prueba_ia_{int(time.time())}.jpg")
            if foto is None:
                raise RuntimeError("Camara no disponible: verifica URL y red")
        destino = EVIDENCE_DIR / f"{foto.stem}_analizada.jpg"
        ia = analizar_imagen(foto, destino)
        print("\n" + resumen_ia(ia))
        print("Estado:", ia["estado"])
        print("Imagen anotada:", destino if destino.is_file() else "No disponible")
        for error in ia["errores"]:
            print("Aviso:", error)
        return

    validar_configuracion()
    inicializar_firebase()
    LOG.info("Firebase conectado")

    if args.simulacro:
        registrar_accidente(datetime.now(ZoneInfo(TZ_NAME)), simulacro=True)
        return

    from servidor.lifecycle import ServiceLifecycle
    STOP.clear()
    lifecycle = ServiceLifecycle('emergency_notifier', STOP)

    hilo = threading.Thread(target=trabajador, daemon=True, name="motosos-events")
    hilo.start()
    cliente = mqtt.Client(
        callback_api_version=mqtt.CallbackAPIVersion.VERSION2,
        client_id=f"motosos_notificador_{uuid.uuid4().hex[:8]}",
    )
    cliente.on_connect = on_connect
    cliente.on_disconnect = on_disconnect
    cliente.on_subscribe = on_subscribe
    cliente.on_message = on_message
    try:
        cliente.connect(MQTT_BROKER, MQTT_PORT, keepalive=MQTT_KEEPALIVE)
        LOG.info("Escuchando emergencias Moto-SOS...")
        cliente.loop_start()
        while not STOP.is_set():
            try:
                db.reference('moto_sos/configuracion/servicios/emergencias').update({
                    'estado': 'CONECTADO' if MQTT_CONNECTED.is_set() else 'SIN_MQTT',
                    'ultimo_latido': int(time.time() * 1000),
                })
                lifecycle.report('CONECTADO' if MQTT_CONNECTED.is_set() and MQTT_SUBSCRIBED.is_set() else 'SIN_MQTT',
                                 mqtt=MQTT_CONNECTED.is_set(), firebase=True, subscription=MQTT_SUBSCRIBED.is_set())
            except Exception as exc:
                lifecycle.report('ERROR_FIREBASE', mqtt=MQTT_CONNECTED.is_set(),
                                 firebase=False, error=type(exc).__name__)
                LOG.error('Latido de emergencias: %s', type(exc).__name__)
            STOP.wait(5)
    except KeyboardInterrupt:
        LOG.info("Deteniendo servicio...")
    finally:
        # No interrumpe el trabajo de otras terminales.
        cliente.disconnect()
        cliente.loop_stop()
        STOP.set()
        hilo.join(timeout=3)
        lifecycle.report('DETENIDO', mqtt=False)


if __name__ == "__main__":
    main()
