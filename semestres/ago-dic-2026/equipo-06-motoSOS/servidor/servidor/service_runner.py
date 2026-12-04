# PROYECTO: MotoSOS
# MATERIA: Sistemas Programables
# INTEGRANTES:
# Alan Mauricio Martínez Coronado — 23240005
# Emmanuel Alejandro García Silva — 23240007
# Cristobal Guerrero Fernandez — 23240014
# OBJETIVO: Implementar service runner en Servidor\servidor.
"""Consola visible por servicio, logs fechados y metadatos para parada selectiva."""
from datetime import datetime
import ctypes
import json
import os
from pathlib import Path
import subprocess
import sys
from zoneinfo import ZoneInfo


def main():
    service = sys.argv[1]
    spec = json.loads(Path(os.environ['MOTOSOS_RUN_SPEC']).read_text(encoding='utf8'))
    if spec['service'] != service:
        raise ValueError('Identidad de servicio no valida')
    if os.name == 'nt':
        ctypes.windll.kernel32.SetConsoleTitleW(spec['title'])
    secrets = []
    try:
        from dotenv import dotenv_values
        secrets = [v for k, v in dotenv_values(Path(spec['bridge']) / '.env').items()
                   if v and any(term in k for term in ('TOKEN', 'PASSWORD', 'SECRET'))]
    except ImportError:
        pass
    with Path(spec['log']).open('a', encoding='utf8', buffering=1) as log:
        def emit(line):
            for secret in secrets:
                line = line.replace(secret, '[REDACTADO]')
            stamped = datetime.now(ZoneInfo('America/Mexico_City')).isoformat(timespec='seconds') + ' ' + line.rstrip()
            print(stamped, flush=True)
            log.write(stamped + '\n')
        emit('Iniciando ' + spec['title'])
        proc = subprocess.Popen(spec['command'], cwd=spec['cwd'], env=os.environ.copy(),
                                stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True,
                                encoding='utf8', errors='replace', bufsize=1)
        spec.update(runner_pid=os.getpid(), child_pid=proc.pid)
        Path(spec['manifest']).write_text(json.dumps(spec, indent=2), encoding='utf8')
        try:
            for line in proc.stdout:
                emit(line)
            code = proc.wait()
        except KeyboardInterrupt:
            emit('Esperando parada del servicio...')
            try:
                code = proc.wait(timeout=25)
            except subprocess.TimeoutExpired:
                code = 1
                emit('El proceso no termino; utiliza el BAT DETENER correspondiente.')
        spec.update(exit_code=code, exited=True)
        Path(spec['manifest']).write_text(json.dumps(spec, indent=2), encoding='utf8')
        emit('Servicio finalizado; codigo ' + str(code))
        if code and not Path(os.environ['MOTOSOS_STOP_FILE']).exists() and not os.environ.get('MOTOSOS_NONINTERACTIVE'):
            input('Revisa el error. Presiona Enter para cerrar esta consola.')
        return code


if __name__ == '__main__':
    raise SystemExit(main())
