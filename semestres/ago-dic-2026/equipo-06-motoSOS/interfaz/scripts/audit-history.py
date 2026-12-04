# PROYECTO: MotoSOS
# MATERIA: Sistemas Programables
# INTEGRANTES:
# Alan Mauricio Martínez Coronado — 23240005
# Emmanuel Alejandro García Silva — 23240007
# Cristobal Guerrero Fernandez — 23240014
# OBJETIVO: Automatizar el procedimiento audit history del proyecto MotoSOS.
"""Auditoría y respaldo de historiales MotoSOS. Firebase y Storage: sólo GET.

No importa módulos de servicios, publica MQTT, envía Telegram ni ofrece --apply.
Ejecutar con el Python de MotoSOS_Bridge; --verify no requiere conexión.
"""
from __future__ import annotations

import argparse
from collections import Counter
from datetime import datetime, timezone
from email.utils import parsedate_to_datetime
import hashlib
import json
from pathlib import Path
import re
from urllib.parse import quote


COLLECTIONS = (
    "historico_accidentes", "vistas/emergencias", "vistas/analisis",
    "vistas/fotografias", "vistas/ubicaciones_eventos", "vistas/incidentes_activos",
    "resoluciones",
)
SINGLETONS = ("vistas/meta", "vistas/ultima_fotografia")


def digest(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def canonical(value) -> bytes:
    return json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":")).encode("utf-8")


def newest_ids(collection, limit=25):
    return sorted(collection, key=lambda key: (collection[key].get("timestamp", 0), key), reverse=True)[:limit]


def classify(history, visible_ids):
    """La declaración del usuario se acota al lote reconstruido; no a toda la BD."""
    result = {}
    for key, event in history.items():
        if event.get("tipo") == "SIMULACRO":
            category, evidence = "PRUEBA_EXPLICITA", "tipo=SIMULACRO"
        elif key in visible_ids:
            category = "LOTE_25_DECLARADO_POR_USUARIO"
            evidence = "Lote de 25 reconstruido por timestamp+ID de vistas/emergencias; usuario declara que el lote visible es de pruebas. Revalidar estos IDs al autorizar."
        else:
            category, evidence = "SIN_CONFIRMAR_CONSERVAR", "Sin marca explícita de prueba ni pertenencia al lote visible de 25. La antigüedad no es evidencia."
        result[key] = {"clasificacion": category, "evidencia": evidence}
    return result


def redact_secrets(value, secrets):
    redactions = []
    sensitive = re.compile(r"^(private_key|access_token|refresh_token|client_secret|password|telegram_token|telegram_bot_token)$", re.I)
    token_url = re.compile(r"(?<=api\.telegram\.org/bot)[^/\s\"']+")

    def walk(item, path):
        if isinstance(item, dict):
            return {key: replace(entry, f"{path}/{key}", bool(sensitive.match(key))) for key, entry in item.items()}
        if isinstance(item, list):
            return [walk(entry, f"{path}/{index}") for index, entry in enumerate(item)]
        if isinstance(item, str):
            new = token_url.sub("[CREDENCIAL_OMITIDA]", item)
            for secret in secrets:
                if secret:
                    new = new.replace(secret, "[CREDENCIAL_OMITIDA]")
            if new != item:
                redactions.append(path)
            return new
        return item

    def replace(item, path, sensitive_key):
        if sensitive_key and item is not None:
            redactions.append(path)
            return "[CREDENCIAL_OMITIDA]"
        return walk(item, path)

    return walk(value, ""), redactions


def verify(folder):
    folder = Path(folder).resolve()
    manifest = json.loads((folder / "manifest.json").read_text(encoding="utf-8"))
    for name, entry in manifest["files"].items():
        target = (folder / name).resolve()
        if not target.is_relative_to(folder):
            raise ValueError("Ruta fuera del respaldo")
        data = target.read_bytes()
        if len(data) != entry["bytes"] or digest(data) != entry["sha256"]:
            raise ValueError(f"Integridad incorrecta: {name}")
        if name.endswith(".json"):
            json.loads(data)
    snapshot = json.loads((folder / "snapshot.json").read_text(encoding="utf-8"))
    for path, expected in manifest.get("snapshot_path_sha256", {}).items():
        if path not in snapshot["paths"] or digest(canonical(snapshot["paths"][path])) != expected:
            raise ValueError(f"Contenido incompleto: {path}")
    history = snapshot["paths"]["historico_accidentes"] or {}
    if sorted(history) != manifest["original_ids"]:
        raise ValueError("IDs originales incompletos")
    plan = json.loads((folder / "dry-run.json").read_text(encoding="utf-8"))
    if set(plan["proposed_ids"]) | set(plan["preserved_ids"]) != set(history):
        raise ValueError("La clasificación no cubre el historial")
    if set(plan["proposed_ids"]) & set(plan["preserved_ids"]):
        raise ValueError("Clasificación solapada")
    if len(set(plan["proposed_ids"])) != len(plan["proposed_ids"]) or len(set(plan["preserved_ids"])) != len(plan["preserved_ids"]):
        raise ValueError("IDs duplicados en el plan")
    subset = json.loads((folder / "proposed-records.json").read_text(encoding="utf-8"))
    if subset != {key: history[key] for key in plan["proposed_ids"]}:
        raise ValueError("Respaldo del conjunto propuesto incompleto")
    return {"verified": True, "files": len(manifest["files"]), "records": len(history), "proposed": len(plan["proposed_ids"]), "preserved": len(plan["preserved_ids"])}


class ReadOnlyFirebase:
    def __init__(self, config, bridge):
        from firebase_admin import credentials
        from google.auth.transport.requests import AuthorizedSession

        path = Path(config.get("FIREBASE_CREDENTIALS") or "secrets/serviceAccountKey.json")
        path = path if path.is_absolute() else bridge / path
        certificate = credentials.Certificate(str(path))
        self.session = AuthorizedSession(certificate.get_credential().with_scopes([
            "https://www.googleapis.com/auth/firebase.database",
            "https://www.googleapis.com/auth/userinfo.email",
            "https://www.googleapis.com/auth/devstorage.read_only",
        ]))
        self.url = (config.get("FIREBASE_DATABASE_URL") or "https://moto-sos-7b12e-default-rtdb.firebaseio.com").rstrip("/")
        self.dates = []
        self.secrets = [v for k, v in config.items() if v and len(v) >= 8 and re.search(r"TOKEN|SECRET|PASSWORD|PRIVATE_KEY", k)]
        self.secrets.append(json.loads(path.read_text(encoding="utf-8"))["private_key"])

    def get(self, path, shallow=False):
        allowed = {*COLLECTIONS, *SINGLETONS, "telemetria_actual", "configuracion/telemetry_bridge", "configuracion/control_bridge", "configuracion/servicios/emergencias"}
        if path not in allowed and not (path == "" and shallow):
            raise ValueError("Ruta fuera de la auditoría de lectura")
        response = self.session.get(f"{self.url}/moto_sos/{path}.json" if path else f"{self.url}/moto_sos.json", params={"shallow": "true"} if shallow else None, timeout=20)
        if response.status_code != 200:
            raise RuntimeError(f"Lectura Firebase falló: {path or 'shallow'}, HTTP {response.status_code}")
        date = response.headers.get("Date")
        if date:
            self.dates.append({"path": path, "http_date": date, "utc": parsedate_to_datetime(date).isoformat()})
        return response.json()

    def storage_metadata(self, bucket, path):
        response = self.session.get(f"https://storage.googleapis.com/storage/v1/b/{quote(bucket, safe='')}/o/{quote(path, safe='')}", params={"fields": "name,size,md5Hash,generation,updated"}, timeout=20)
        return {"http_status": response.status_code, "metadata": response.json() if response.status_code == 200 else None}


def run_audit(bridge, output):
    from dotenv import dotenv_values

    config = dotenv_values(bridge / ".env")
    client = ReadOnlyFirebase(config, bridge)
    started = datetime.now(timezone.utc).isoformat()
    root_keys = sorted((client.get("", shallow=True) or {}).keys())
    paths = {path: client.get(path) for path in (*COLLECTIONS, *SINGLETONS)}
    history = paths["historico_accidentes"] or {}
    # No se finaliza un respaldo si alguno de los nodos ha cambiado durante la lectura.
    for path in (*COLLECTIONS, *SINGLETONS):
        if canonical(client.get(path)) != canonical(paths[path]):
            raise RuntimeError(f"Datos en escritura: {path}; repetir auditoría sin modificar servicios")
    source = "vistas/emergencias" if (paths["vistas/meta"] or {}).get("completa") is True else "historico_accidentes"
    visible = newest_ids(paths[source] or {})
    classification = classify(history, visible)
    proposed = sorted(key for key, item in classification.items() if item["clasificacion"] != "SIN_CONFIRMAR_CONSERVAR")
    preserved = sorted(set(history) - set(proposed))
    snapshot, redactions = redact_secrets({"paths": paths}, client.secrets)

    output.mkdir(parents=True, exist_ok=False)
    files = {}

    def write(name, value):
        data = (json.dumps(value, ensure_ascii=False, indent=2, sort_keys=True) + "\n").encode("utf-8")
        (output / name).write_bytes(data)
        files[name] = {"bytes": len(data), "sha256": digest(data)}

    evidence = []
    for key, event in history.items():
        storage = event.get("foto_storage") or {}
        names = {event.get("foto_local"), event.get("foto_anotada_local"), storage.get("archivo_local"), storage.get("archivo_anotado_local")}
        for name in sorted(n for n in names if isinstance(n, str) and n):
            target = (bridge / "evidencias" / name).resolve()
            base = (bridge / "evidencias").resolve()
            if not target.is_relative_to(base):
                evidence.append({"id": key, "name": name, "status": "RUTA_FUERA_DE_EVIDENCIAS_NO_LEIDA"})
                continue
            if target.is_file():
                data = target.read_bytes()
                relative = f"evidence/{target.relative_to(base).as_posix()}"
                dest = output / relative
                dest.parent.mkdir(parents=True, exist_ok=True)
                dest.write_bytes(data)
                files[relative] = {"bytes": len(data), "sha256": digest(data)}
                evidence.append({"id": key, "name": name, "status": "COPIADA_VERIFICADA", **files[relative]})
            else:
                evidence.append({"id": key, "name": name, "status": "NO_EXISTE_EN_DIRECTORIO_LOCAL"})
        if storage.get("origen") == "CLOUD_STORAGE":
            bucket = storage.get("bucket") or config.get("FIREBASE_STORAGE_BUCKET")
            path = storage.get("ruta")
            evidence.append({"id": key, "bucket": bucket, "path": path, "storage": client.storage_metadata(bucket, path) if bucket and path else {"status": "REFERENCIA_INCOMPLETA"}})

    relationships = {}
    for path in COLLECTIONS[1:]:
        collection = paths[path] or {}
        relationships[path] = {"count": len(collection), "orphan_ids": sorted(set(collection) - set(history)), "missing_history_ids": sorted(set(history) - set(collection)), "proposed_present": sorted(set(collection) & set(proposed))}
    health = {}
    telemetry = client.get("telemetria_actual") or {}
    health["telemetry"] = {k: telemetry.get(k) for k in ["ultima_actualizacion", "dispositivo_estado", "dispositivo_ultima_confirmacion", "estado_alerta", "estado_emergencia", "emergencia_confirmada"]}
    for path in ["configuracion/telemetry_bridge", "configuracion/control_bridge", "configuracion/servicios/emergencias"]:
        item = client.get(path) or {}
        health[path] = {k: item[k] for k in ["estado", "ultimo_latido", "version", "mqtt_conectado"] if k in item}
    for name in ["mqtt_bridge", "emergency_notifier", "firebase_commands"]:
        status_path = bridge / ".runtime" / f"{name}.status.json"
        if status_path.is_file():
            status = json.loads(status_path.read_text(encoding="utf-8"))
            health[f"runtime/{name}"] = {k: status[k] for k in ["pid", "estado", "actualizado", "mqtt", "firebase", "subscription", "listener"] if k in status}

    plan = {
        "mode": "dry-run", "firebase_writes": 0, "storage_writes": 0,
        "approval_required": True, "source_for_visible_page": source,
        "visible_25_ids": visible, "classification": classification,
        "proposed_ids": proposed, "preserved_ids": preserved,
        "proposed_registry_paths": [f"moto_sos/vistas/meta/historial_operativo/archivados/{key}" for key in proposed],
        "new_stage_path": "moto_sos/vistas/meta/historial_operativo/inicio_real",
        "new_stage_value_after_approval_only": {".sv": "timestamp"},
        "strategy": "Registro reversible por ID fuera de los incidentes; conservar fuentes, proyecciones, resoluciones y fotografías. Exclusión compartida en la web tras autorización.",
        "warning": "Los 25 IDs son una reconstrucción de la consulta, no una inspección de una pestaña abierta. Confirmar el conjunto exacto al autorizar. Los registros sin evidencia siguen conservados.",
    }
    write("snapshot.json", snapshot)
    write("proposed-records.json", {key: snapshot["paths"]["historico_accidentes"][key] for key in proposed})
    write("dry-run.json", plan)
    write("restore-dry-run.json", {
        "mode": "PLAN_ONLY_NOT_EXECUTABLE", "firebase_writes": 0,
        "preconditions": "Después de aplicar, sólo retirar marcas que conserven el lote autorizado. No tocar marcas de otro lote ni fuentes/proyecciones. Mantener inicio_real si ya existen registros nuevos.",
        "registry_values_after_restore": {path: None for path in plan["proposed_registry_paths"]},
        "source_record_writes": [], "storage_writes": [],
    })
    write("relationships.json", relationships)
    write("evidence.json", evidence)
    write("health.json", {"read_at_utc": datetime.now(timezone.utc).isoformat(), "observations": health})
    write("server-time.json", {"source": "HTTP Date de respuestas GET autenticadas de Firebase; aún no se establece el inicio real", "responses": client.dates})
    write("manifest.json", {
        "version": 1, "mode": "READ_ONLY", "started_utc": started,
        "completed_utc": datetime.now(timezone.utc).isoformat(), "database_url": client.url,
        "root_keys_shallow": root_keys, "original_ids": sorted(history),
        "counts": {path: len(paths[path] or {}) for path in COLLECTIONS},
        "types": dict(Counter(event.get("tipo") for event in history.values())),
        "classification_counts": dict(Counter(item["clasificacion"] for item in classification.values())),
        "credential_redacted_paths": redactions,
        "snapshot_path_sha256": {path: digest(canonical(value)) for path, value in snapshot["paths"].items()},
        "consistency": "Todos los historiales/proyecciones/resoluciones/meta coincidieron en dos lecturas completas. No es una transacción global; revalidar al aplicar.",
        "files": dict(files),
    })
    result = verify(output)
    print(json.dumps({"backup": str(output), **result, "redactions": len(redactions), "types": dict(Counter(event.get("tipo") for event in history.values())), "classification": dict(Counter(item["clasificacion"] for item in classification.values())), "root_keys": root_keys, "photo_checks": dict(Counter(item.get("status", "CLOUD_METADATA") for item in evidence))}, ensure_ascii=True))
    client.session.close()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--bridge", type=Path, default=Path(__file__).resolve().parents[2] / "servidor")
    parser.add_argument("--output", type=Path)
    parser.add_argument("--verify", type=Path)
    args = parser.parse_args()
    if args.verify:
        print(json.dumps(verify(args.verify)))
    else:
        output = args.output or Path(__file__).resolve().parents[1] / ".private-evidence" / ("historial-" + datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%S%fZ"))
        run_audit(args.bridge.resolve(), output.resolve())
