# PROYECTO: MotoSOS
# MATERIA: Sistemas Programables
# INTEGRANTES:
# Alan Mauricio Martínez Coronado — 23240005
# Emmanuel Alejandro García Silva — 23240007
# Cristobal Guerrero Fernandez — 23240014
# OBJETIVO: Automatizar el procedimiento archive history del proyecto MotoSOS.
"""Archivado reversible por IDs fijos. Escribe sólo vistas/meta/historial_operativo.

No importa servicios MQTT/Telegram ni cambia fuentes, proyecciones o evidencias.
Primero --prepare; --apply exige un plan respaldado; --restore conserva trazabilidad.
"""
from __future__ import annotations
import argparse
import copy
from datetime import datetime, timezone
import importlib.util
import json
from pathlib import Path

spec = importlib.util.spec_from_file_location('history_audit', Path(__file__).with_name('audit-history.py'))
audit = importlib.util.module_from_spec(spec)
spec.loader.exec_module(audit)
REGISTRY = 'moto_sos/vistas/meta/historial_operativo'
SERVER_TIME = {'.sv': 'timestamp'}


def plan_for(snapshot, batch):
    paths = snapshot['paths']
    history = paths['historico_accidentes'] or {}
    classifications = audit.classify(history, audit.newest_ids(paths['vistas/emergencias'] or {}))
    records = {}
    for key, event in history.items():
        pending = [event.get('estado'), (event.get('analisis_ia') or {}).get('estado'), (event.get('foto_storage') or {}).get('estado')]
        if any(state in ('PROCESANDO', 'PENDIENTE') for state in pending):
            raise ValueError('Hay un registro pendiente: ' + key)
        classified = classifications[key]['clasificacion'] != 'SIN_CONFIRMAR_CONSERVAR'
        records[key] = {
            'sha256': audit.digest(audit.canonical(event)),
            'clasificacion': 'PRUEBA_HISTORICA' if classified else 'HISTORICO_SIN_CLASIFICAR',
            'evidencia': classifications[key]['evidencia'],
            'tipo_original': event.get('tipo', 'DESCONOCIDO'),
        }
    return {'version': 1, 'lote': batch, 'records': records,
            'alcance': 'IDs del respaldo fijo; autorización del usuario para dejar limpios los tres historiales. No clasifica como pruebas los históricos sin confirmar.'}


def transition(current, plan, restore=False):
    registry = copy.deepcopy(current or {})
    marks = registry.setdefault('archivados', {})
    for key, item in plan['records'].items():
        old = marks.get(key)
        if restore:
            if not old or old.get('lote') != plan['lote'] or old.get('sha256') != item['sha256']:
                raise ValueError('Marca ajena al lote o modificada: ' + key)
            marks[key] = {**old, 'estado': 'RESTAURADO', 'restaurado_en': SERVER_TIME}
        else:
            if old and (old.get('lote') != plan['lote'] or old.get('sha256') != item['sha256'] or old.get('estado') != 'ARCHIVADO'):
                raise ValueError('Conflicto de archivado: ' + key)
            marks[key] = old or {**item, 'estado': 'ARCHIVADO', 'lote': plan['lote'], 'archivado_en': SERVER_TIME}
    if not restore:
        registry.setdefault('inicio_real', SERVER_TIME)
    batches = registry.setdefault('lotes', {})
    batch = batches.setdefault(plan['lote'], {'creado_en': SERVER_TIME, 'ids': sorted(plan['records']), 'cantidad': len(plan['records']), 'alcance': plan['alcance']})
    batch['estado'] = 'RESTAURADO' if restore else 'ARCHIVADO'
    batch['actualizado_en'] = SERVER_TIME
    return registry


def check_sources(history, plan):
    for key, item in plan['records'].items():
        if key not in history or audit.digest(audit.canonical(history[key])) != item['sha256']:
            raise ValueError('El original cambió o falta; abortar: ' + key)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument('--prepare', type=Path, metavar='BACKUP')
    mode.add_argument('--apply', type=Path, metavar='PLAN')
    mode.add_argument('--restore', type=Path, metavar='PLAN')
    parser.add_argument('--bridge', type=Path, default=Path(__file__).resolve().parents[2] / 'servidor')
    parser.add_argument('--output', type=Path)
    args = parser.parse_args()
    from dotenv import dotenv_values
    config = dotenv_values(args.bridge / '.env')
    client = audit.ReadOnlyFirebase(config, args.bridge)
    if args.prepare:
        if args.output is None:
            raise ValueError('--prepare requiere --output en una carpeta nueva')
        audit.verify(args.prepare)
        snapshot = json.loads((args.prepare / 'snapshot.json').read_text(encoding='utf8'))
        plan = plan_for(snapshot, 'historial-' + datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%S%fZ'))
        current = client.get('historico_accidentes') or {}
        check_sources(current, plan)
        args.output.mkdir(parents=True, exist_ok=False)
        audit.run_audit(args.bridge.resolve(), (args.output / 'backup-before').resolve())
        plan['backup'] = str((args.output / 'backup-before').resolve())
        plan['backup_manifest_sha256'] = audit.digest((args.output / 'backup-before/manifest.json').read_bytes())
        (args.output / 'plan.json').write_text(json.dumps(plan, indent=2, ensure_ascii=False), encoding='utf8')
        print(json.dumps({'plan': str(args.output / 'plan.json'), 'ids': len(plan['records']), 'writes': 0}))
        return
    plan_path = args.apply or args.restore
    plan = json.loads(plan_path.read_text(encoding='utf8'))
    backup = Path(plan['backup'])
    audit.verify(backup)
    if audit.digest((backup / 'manifest.json').read_bytes()) != plan['backup_manifest_sha256']:
        raise ValueError('Manifiesto alterado')
    backed = json.loads((backup / 'snapshot.json').read_text(encoding='utf8'))['paths']
    check_sources(backed['historico_accidentes'], plan)
    before = {path: client.get(path) for path in audit.COLLECTIONS}
    check_sources(before['historico_accidentes'] or {}, plan)
    # Narrow transaction: no write capability for a path outside REGISTRY.
    import firebase_admin
    from firebase_admin import credentials, db
    credential = Path(config.get('FIREBASE_CREDENTIALS') or 'secrets/serviceAccountKey.json')
    if not credential.is_absolute():
        credential = args.bridge / credential
    app = firebase_admin.initialize_app(credentials.Certificate(str(credential)), {'databaseURL': client.url, 'httpTimeout': 20}, name=plan['lote'])
    try:
        reference = db.reference(REGISTRY, app=app)
        before_registry = reference.get()
        journal = plan_path.parent / ('restore' if args.restore else 'apply')
        journal.mkdir(exist_ok=False)
        (journal / 'registry-before.json').write_text(json.dumps(before_registry, indent=2), encoding='utf8')
        # Revalidate target records immediately before the narrow transaction.
        check_sources(client.get('historico_accidentes') or {}, plan)
        reference.transaction(lambda current: transition(current, plan, bool(args.restore)))
        resolved = reference.get()
        if not isinstance(resolved.get('inicio_real'), (int, float)):
            raise ValueError('Firebase no devolvió el timestamp de servidor resuelto')
        after = {path: client.get(path) for path in audit.COLLECTIONS}
        unchanged = {path: audit.canonical(before[path]) == audit.canonical(after[path]) for path in audit.COLLECTIONS}
        result = {'registry_path': REGISTRY, 'lote': plan['lote'], 'ids': len(plan['records']),
                  'estado': 'RESTAURADO' if args.restore else 'ARCHIVADO', 'inicio_real': resolved.get('inicio_real'),
                  'collections_unchanged_during_operation': unchanged}
        (journal / 'registry-after.json').write_text(json.dumps(resolved, indent=2, ensure_ascii=False), encoding='utf8')
        (journal / 'result.json').write_text(json.dumps(result, indent=2), encoding='utf8')
        print(json.dumps(result))
    finally:
        firebase_admin.delete_app(app)


if __name__ == '__main__':
    main()
