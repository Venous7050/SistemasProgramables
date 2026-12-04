# PROYECTO: MotoSOS
# MATERIA: Sistemas Programables
# INTEGRANTES:
# Alan Mauricio Martínez Coronado — 23240005
# Emmanuel Alejandro García Silva — 23240007
# Cristobal Guerrero Fernandez — 23240014
# OBJETIVO: Coordinar inicio, diagnóstico y parada selectiva de los servicios MotoSOS.
"""Control unico de los dos BAT: identidad, salud real, logs y parada selectiva."""
from __future__ import annotations

import argparse
import ctypes
import importlib.util
import json
import os
from pathlib import Path
import re
import shutil
import socket
import subprocess
import sys
import time
import urllib.request
import webbrowser
from datetime import datetime
from zoneinfo import ZoneInfo

ROOT = Path(__file__).resolve().parents[1]
RUNTIME = ROOT / '.runtime'
TITLES = {'mqtt_bridge': 'MOTOSOS | MQTT', 'firebase_commands': 'MOTOSOS | COMANDOS',
          'emergency_notifier': 'MOTOSOS | EMERGENCIAS', 'camera_gateway': 'MOTOSOS | CAMARA Y YOLO', 'web': 'MOTOSOS | WEB'}
BRIDGE_SERVICES = ('mqtt_bridge', 'firebase_commands', 'emergency_notifier', 'camera_gateway')


class ConsoleLog:
    def __init__(self, console, log):
        self.console, self.log, self.pending = console, log, ''

    def write(self, text):
        self.console.write(text)
        self.pending += text
        while '\n' in self.pending:
            line, self.pending = self.pending.split('\n', 1)
            self.log.write(datetime.now(ZoneInfo('America/Mexico_City')).isoformat(timespec='seconds') + ' ' + line + '\n')

    def flush(self):
        self.console.flush(); self.log.flush()


def settings():
    from dotenv import dotenv_values
    values = {**dotenv_values(ROOT / '.env'), **os.environ}
    web = Path(values.get('MOTOSOS_WEB_PATH') or ROOT.parent / 'interfaz').resolve()
    def port(key, default):
        value = int(values.get(key) or default)
        if not 1024 <= value <= 65535:
            raise ValueError(key + ' fuera de rango')
        return value
    return values, web, port('MOTOSOS_GATEWAY_PORT', 8765), port('MOTOSOS_WEB_PORT', 5173)


def processes():
    command = "@(Get-CimInstance Win32_Process | Where-Object { $_.Name -in 'python.exe','node.exe','cmd.exe','powershell.exe','pwsh.exe' } | ForEach-Object { [pscustomobject]@{pid=$_.ProcessId; parent=$_.ParentProcessId; name=$_.Name; cmd=$_.CommandLine; created=$_.CreationDate.ToUniversalTime().ToString('o')} }) | ConvertTo-Json -Compress"
    value = subprocess.check_output(['powershell.exe', '-NoProfile', '-NonInteractive', '-Command', command],
                                    text=True, encoding='utf8', errors='replace', creationflags=0x08000000)
    result = json.loads(value or '[]')
    return result if isinstance(result, list) else [result]


def matches(process, service, web):
    cmd = (process.get('cmd') or '').lower().replace('\\', '/')
    if service in ('web', 'camera_gateway'):
        # Admitir la ruta .bin/../vite de npm antiguo, conservando el limite de
        # directorio: MotoSOS_Web_backup no pertenece a este proyecto.
        target = 'vite/bin/vite.js' if service == 'web' else 'server/bridge-gateway.mjs'
        prefix = str(web).lower().replace('\\', '/').rstrip('/') + '/'
        return process['name'] == 'node.exe' and prefix in cmd and target in cmd
    executable = str(ROOT / '.venv/Scripts/python.exe').lower().replace('\\', '/')
    return process['name'] == 'python.exe' and bool(re.search(re.escape(executable) + r'(?=["\s]|$)', cmd)) and bool(re.search(r'\s-m\s+servidor\.' + re.escape(service) + r'(?:\s|$)', cmd))


def groups(service, web, inventory=None):
    found = [p for p in inventory or processes() if matches(p, service, web)]
    ids = {p['pid'] for p in found}
    return [p for p in found if p['parent'] not in ids]


def node_path(web):
    choices = list((web / '.tools').glob('node-*-win-x64/node.exe'))
    if shutil.which('node'):
        choices.append(Path(shutil.which('node')))
    for choice in reversed(sorted(choices)):
        version = subprocess.check_output([str(choice), '--version'], text=True).strip()
        parts = tuple(map(int, version.lstrip('v').split('.')[:2]))
        if parts >= (24, 12):
            return choice
    raise RuntimeError('Se requiere Node.js >=24.12; no se encontro una instalacion compatible.')


def probe(firebase=False):
    command = [sys.executable, '-m', 'servidor.startup_probe'] + (['--firebase'] if firebase else [])
    try:
        return json.loads(subprocess.check_output(command, cwd=ROOT, text=True, encoding='utf8', timeout=25))
    except (subprocess.SubprocessError, ValueError):
        return {'firebase': False, 'firebaseError': 'No se pudo completar el diagnostico dentro del limite'}


def read_json(file):
    try:
        return json.loads(Path(file).read_text(encoding='utf8'))
    except (OSError, ValueError):
        return {}


def http_ready(port, role, expected_pids=None):
    try:
        with urllib.request.urlopen(f'http://127.0.0.1:{port}/motosos-ready', timeout=2) as response:
            body = json.load(response)
            return body.get('role') == role and (expected_pids is None or body.get('pid') in expected_pids)
    except (OSError, ValueError):
        return False


def occupied(port):
    with socket.socket() as listener:
        try:
            listener.bind(('127.0.0.1', port))
            return False
        except OSError:
            return True


def health(service, web, gateway_port, web_port, inventory=None):
    running = groups(service, web, inventory)
    if len(running) > 1:
        return False, 'DUPLICADO: ' + ', '.join(str(p['pid']) for p in running)
    if not running:
        return False, 'DETENIDO'
    if service == 'web':
        return (True, 'DISPONIBLE') if http_ready(web_port, 'motosos-web', {p['pid'] for p in running}) else (False, 'Proceso activo; HTTP no verificado')
    state = read_json(RUNTIME / (service + '.status.json'))
    inventory = inventory or processes()
    fresh = time.time() * 1000 - state.get('actualizado', 0) < 20000
    owned = any(p['pid'] == state.get('pid') and matches(p, service, web) for p in inventory)
    if service == 'camera_gateway':
        if http_ready(gateway_port, 'motosos-gateway', {p['pid'] for p in running}):
            return True, 'DISPONIBLE' if state.get('estado') == 'DISPONIBLE' else 'PREPARANDO CAMARA/YOLO'
        return False, 'Proceso activo; gateway HTTP no verificado'
    if fresh and owned and state.get('mqtt') and state.get('firebase') and state.get('estado') == 'CONECTADO':
        return True, 'CONECTADO'
    return False, state.get('error') or state.get('estado') or 'ACTIVO SIN ESTADO VERIFICABLE (reiniciar con los nuevos BAT)'


def start_service(service, web, gateway_port, web_port, noninteractive):
    running = groups(service, web)
    if running:
        good, detail = health(service, web, gateway_port, web_port)
        print(TITLES[service] + ': ya existe; ' + detail, flush=True)
        if not good:
            raise RuntimeError('La instancia existente no esta sana; revisa el log o detenla con el BAT correspondiente.')
        return
    if service in ('web', 'camera_gateway'):
        port = web_port if service == 'web' else gateway_port
        if occupied(port):
            raise RuntimeError(f'Puerto {port} ocupado por otro proceso; no se termina automaticamente.')
        node = node_path(web)
        script = web / ('node_modules/vite/bin/vite.js' if service == 'web' else 'server/bridge-gateway.mjs')
        if not script.is_file():
            raise RuntimeError('Falta ' + str(script) + '; instala dependencias antes de arrancar.')
        if not (web / 'functions/lib/core/access.js').is_file():
            raise RuntimeError('Falta compilar el backend: npm --prefix functions run build')
        command = [str(node), str(script)]
        cwd = web
        if service == 'web':
            command += ['--host', '127.0.0.1', '--port', str(web_port), '--strictPort']
    else:
        command = [sys.executable, '-u', '-m', 'servidor.' + service]
        cwd = ROOT
    RUNTIME.mkdir(exist_ok=True)
    (ROOT / 'logs').mkdir(exist_ok=True)
    stop_file = RUNTIME / (service + '.stop')
    if stop_file.exists():
        stop_file.unlink()
    log = ROOT / 'logs' / (service + '_' + time.strftime('%Y%m%d_%H%M%S') + '.log')
    spec_file = RUNTIME / (service + '.spec.json')
    spec = dict(service=service, title=TITLES[service], bridge=str(ROOT), cwd=str(cwd),
                command=command, log=str(log), manifest=str(RUNTIME / (service + '.json')))
    spec_file.write_text(json.dumps(spec, indent=2), encoding='utf8')
    Path(spec['manifest']).write_text(json.dumps(spec), encoding='utf8')
    environment = {**os.environ, 'MOTOSOS_RUN_SPEC': str(spec_file), 'MOTOSOS_BRIDGE_PATH': str(ROOT),
                   'MOTOSOS_STOP_FILE': str(stop_file), 'MOTOSOS_STATUS_FILE': str(RUNTIME / (service + '.status.json')),
                   'PYTHONIOENCODING': 'utf-8'}
    if noninteractive:
        environment['MOTOSOS_NONINTERACTIVE'] = '1'
    subprocess.Popen([sys.executable, '-u', '-m', 'servidor.service_runner', service], cwd=ROOT,
                     env=environment, creationflags=subprocess.CREATE_NEW_CONSOLE)
    print('INICIANDO ' + TITLES[service] + '; log: ' + str(log), flush=True)
    deadline = time.monotonic() + (50 if service == 'camera_gateway' else 30)
    while time.monotonic() < deadline:
        good, detail = health(service, web, gateway_port, web_port)
        if good and (service != 'camera_gateway' or detail == 'DISPONIBLE'):
            print(TITLES[service] + ': ' + detail, flush=True)
            return
        manifest = read_json(spec['manifest'])
        if manifest.get('exited'):
            raise RuntimeError('El servicio termino con codigo ' + str(manifest.get('exit_code')) + '; consulta ' + str(log))
        time.sleep(.7)
    raise RuntimeError(TITLES[service] + ': no se confirmo disponibilidad; revisar consola y log')


def signal_console(pid, allowed):
    kernel = ctypes.windll.kernel32
    kernel.FreeConsole()
    if not kernel.AttachConsole(pid):
        return False
    kernel.SetConsoleCtrlHandler(None, True)
    buffer = (ctypes.c_uint32 * 256)()
    count = kernel.GetConsoleProcessList(buffer, 256)
    if count <= 0 or count > 256 or not set(buffer[:count]).issubset(set(allowed + [os.getpid()])):
        kernel.FreeConsole()
        return False
    delivered = bool(kernel.GenerateConsoleCtrlEvent(0, 0))
    time.sleep(.3)
    kernel.FreeConsole()
    return delivered


def stop_service(service, web):
    inventory = processes()
    found = [p for p in inventory if matches(p, service, web)]
    if not found:
        print(TITLES[service] + ': ya esta detenido')
        return
    (RUNTIME / (service + '.stop')).write_text('STOP', encoding='ascii')
    manifest = read_json(RUNTIME / (service + '.json'))
    managed = any(p['pid'] == manifest.get('child_pid') for p in found)
    if not managed:
        allowed = {p['pid'] for p in found}
        by_id = {p['pid']: p for p in inventory}
        for process in found:
            parent = by_id.get(process['parent'])
            while parent and (parent['name'] in ('cmd.exe', 'powershell.exe', 'pwsh.exe') or str(web).lower() in (parent.get('cmd') or '').lower()):
                allowed.add(parent['pid'])
                parent = by_id.get(parent['parent'])
        for root in groups(service, web, inventory):
            subprocess.run([sys.executable, '-m', 'servidor.arranque', 'signal', '--pid', str(root['pid']), '--allowed', ','.join(map(str, allowed))],
                           cwd=ROOT, creationflags=0x08000000, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    print('Deteniendo ' + TITLES[service] + '...', flush=True)
    deadline = time.monotonic() + 25
    while time.monotonic() < deadline:
        if not groups(service, web):
            print(TITLES[service] + ': DETENIDO')
            return
        time.sleep(.5)
    # Solo PIDs originales con identidad y fecha de creacion aun coincidentes.
    current = {p['pid']: p for p in processes()}
    for process in reversed(found):
        actual = current.get(process['pid'])
        if actual and actual['created'] == process['created'] and matches(actual, service, web):
            print('Tiempo de parada agotado; finalizacion selectiva PID ' + str(actual['pid']), flush=True)
            os.kill(actual['pid'], 15)
    time.sleep(.5)
    if groups(service, web):
        raise RuntimeError('Persisten procesos de ' + service + '; revisar los PIDs indicados.')


def summary(web, gateway_port, web_port):
    print('\n===========================================\n       MOTOSOS - ESTADO GENERAL\n===========================================')
    data = probe(firebase=True)
    print('PYTHON:             ' + data.get('python', 'SIN VERIFICAR'))
    print('ENTORNO VIRTUAL:    ' + ('VERIFICADO' if data.get('venv') else 'NO VERIFICADO'))
    print('FIREBASE:           ' + ('CONECTADO' if data.get('firebase') else data.get('firebaseError', 'SIN VERIFICAR')))
    inventory = processes()
    readiness = []
    for service in TITLES:
        good, detail = health(service, web, gateway_port, web_port, inventory)
        readiness.append(good)
        print(f'{service.upper():20} {detail}')
    camera = read_json(RUNTIME / 'camera_gateway.status.json')
    print('CAMARA IP:          ' + ('DISPONIBLE (JPEG real)' if data.get('cameraAvailable') else data.get('cameraError', 'SIN VERIFICAR')))
    print('URL CAMARA:         ' + str(data.get('camera', 'SIN CONFIGURAR')))
    gateway_ok = readiness[list(TITLES).index('camera_gateway')]
    model_verified = gateway_ok and camera.get('modelLoaded')
    print('MODELO YOLO:        ' + ('VERIFICADO AL ARRANQUE; REUTILIZADO BAJO DEMANDA' if model_verified else camera.get('modelError', 'SIN VERIFICAR')))
    age = time.time() * 1000 - (data.get('telemetryAt') or 0)
    print('ESP32 TELEMETRIA:   ' + ('RECIENTE' if age < 15000 else 'SIN PUBLICACIONES RECIENTES'))
    ready = all(readiness) and data.get('cameraAvailable') and model_verified and age < 15000
    print('SISTEMA LISTO PARA PRUEBAS EN VIVO' if ready else 'ARRANQUE PARCIAL: revisar componentes pendientes')
    print('===========================================', flush=True)
    return ready


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('action', choices=['start-bridge', 'start-web', 'stop-bridge', 'stop-web', 'status', 'check-bridge', 'check-web', 'signal'])
    parser.add_argument('--no-browser', action='store_true')
    parser.add_argument('--noninteractive', action='store_true')
    parser.add_argument('--pid', type=int)
    parser.add_argument('--allowed', default='')
    args = parser.parse_args()
    if args.action == 'signal':
        return 0 if signal_console(args.pid, [int(p) for p in args.allowed.split(',') if p]) else 1
    RUNTIME.mkdir(exist_ok=True)
    (ROOT / 'logs').mkdir(exist_ok=True)
    log = (ROOT / 'logs' / ('arranque_' + time.strftime('%Y%m%d_%H%M%S') + '.log')).open('a', encoding='utf8', buffering=1)
    sys.stdout = ConsoleLog(sys.stdout, log)
    import msvcrt
    with (RUNTIME / 'launcher.lock').open('a+b') as lock:
        lock.seek(0); lock.write(b'0'); lock.flush(); lock.seek(0)
        deadline = time.monotonic() + 120
        announced = False
        while True:
            try:
                lock.seek(0)
                msvcrt.locking(lock.fileno(), msvcrt.LK_NBLCK, 1)
                break
            except OSError:
                if not announced:
                    print('Esperando a que termine la otra operacion MotoSOS...', flush=True)
                    announced = True
                if time.monotonic() >= deadline:
                    print('No se obtuvo el control del lanzador en 120 segundos.')
                    return 1
                time.sleep(.5)
        try:
            values, web, gateway_port, web_port = settings()
            if args.action.startswith('stop-'):
                for service in (reversed(BRIDGE_SERVICES) if args.action == 'stop-bridge' else ('web',)):
                    stop_service(service, web)
                return 0
            if args.action == 'status':
                summary(web, gateway_port, web_port); return 0
            local = probe()
            if not local.get('env'):
                raise RuntimeError('Falta .env en Servidor')
            if args.action.endswith('web'):
                node = node_path(web)
                npm = node.with_name('npm.cmd')
                if not npm.is_file() and not shutil.which('npm'):
                    raise RuntimeError('No se encontro npm junto a Node ni en PATH.')
                if not (web / 'package.json').is_file() or not (web / 'node_modules/vite/bin/vite.js').is_file():
                    raise RuntimeError('Faltan package.json o dependencias Web. Ejecuta npm ci una vez.')
                from dotenv import dotenv_values
                public = dotenv_values(web / '.env.local')
                required = ('VITE_FIREBASE_API_KEY', 'VITE_FIREBASE_AUTH_DOMAIN', 'VITE_FIREBASE_DATABASE_URL', 'VITE_FIREBASE_PROJECT_ID', 'VITE_FIREBASE_APP_ID')
                missing = [key for key in required if not public.get(key)]
                if missing: raise RuntimeError('Faltan variables Web: ' + ', '.join(missing))
                if values.get('FIREBASE_DATABASE_URL') and public['VITE_FIREBASE_DATABASE_URL'].rstrip('/') != values['FIREBASE_DATABASE_URL'].rstrip('/'):
                    raise RuntimeError('Bridge y Web apuntan a instancias Firebase distintas.')
                package = read_json(web / 'package.json')
                if package.get('scripts', {}).get('dev') != 'vite':
                    raise RuntimeError('El script dev cambio; revisar el punto de entrada antes de iniciarlo.')
                print('Node, npm y dependencias Web VERIFICADOS: ' + str(node))
            else:
                print('Python/venv:', local.get('python'), local.get('venv'))
                if local.get('missing'):
                    if set(local['missing']) & {'firebase_admin', 'paho', 'requests', 'dotenv'}:
                        raise RuntimeError('Dependencias esenciales faltantes: ' + ', '.join(local['missing']))
                    print('AVISO: dependencias de camara/IA faltantes: ' + ', '.join(local['missing']))
                if not Path(values.get('FIREBASE_CREDENTIALS') or ROOT / 'secrets/serviceAccountKey.json').is_absolute():
                    credential = ROOT / values['FIREBASE_CREDENTIALS']
                else: credential = Path(values.get('FIREBASE_CREDENTIALS') or ROOT / 'secrets/serviceAccountKey.json')
                if not credential.is_file(): raise RuntimeError('Falta credencial Firebase configurada')
            if args.action.startswith('check-'):
                print('Configuracion local verificada; no se iniciaron procesos.')
                return 0
            failures = []
            for service in (BRIDGE_SERVICES if args.action == 'start-bridge' else ('web',)):
                try:
                    if service == 'emergency_notifier' and (not values.get('TELEGRAM_TOKEN') or not values.get('TELEGRAM_CHAT_ID')):
                        raise RuntimeError('Configura TELEGRAM_TOKEN y TELEGRAM_CHAT_ID; los otros servicios continuan.')
                    start_service(service, web, gateway_port, web_port, args.noninteractive)
                except Exception as exc:
                    failures.append(service)
                    print('ERROR ' + service + ': ' + str(exc), flush=True)
            summary(web, gateway_port, web_port)
            if args.action == 'start-web' and not args.no_browser and http_ready(web_port, 'motosos-web'):
                webbrowser.open(f'http://127.0.0.1:{web_port}/dashboard')
            return 1 if failures else 0
        finally:
            lock.seek(0); msvcrt.locking(lock.fileno(), msvcrt.LK_UNLCK, 1)


if __name__ == '__main__':
    try:
        raise SystemExit(main())
    except Exception as exc:
        print('ERROR DE ARRANQUE: ' + str(exc), flush=True)
        raise SystemExit(1)
