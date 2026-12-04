# PROYECTO: MotoSOS
# MATERIA: Sistemas Programables
# INTEGRANTES:
# Alan Mauricio Martínez Coronado — 23240005
# Emmanuel Alejandro García Silva — 23240007
# Cristobal Guerrero Fernandez — 23240014
# OBJETIVO: Implementar lifecycle en Servidor\servidor.
"""Estado local y parada cooperativa para procesos MotoSOS identificados."""
import json
import os
from pathlib import Path
import signal
import threading
import time


def close_listener(registration, timeout=5):
    """Firebase SSE puede bloquear resp.close/join en Windows sin trafico."""
    done = threading.Event()
    def close():
        try:
            registration.close()
        finally:
            done.set()
    threading.Thread(target=close, daemon=True).start()
    return done.wait(timeout)


class ServiceLifecycle:
    def __init__(self, service, stop=None):
        self.service = service
        self.stop = stop if stop is not None else threading.Event()
        self.status_file = os.getenv('MOTOSOS_STATUS_FILE')
        self.stop_file = os.getenv('MOTOSOS_STOP_FILE')
        for name in ('SIGINT', 'SIGTERM', 'SIGBREAK'):
            if hasattr(signal, name):
                signal.signal(getattr(signal, name), lambda *_: self.stop.set())
        if self.stop_file:
            threading.Thread(target=self._watch, daemon=True).start()
        self.report('INICIANDO')

    def _watch(self):
        while not self.stop.wait(.25):
            if Path(self.stop_file).is_file():
                self.stop.set()

    def report(self, state, **details):
        if not self.status_file:
            return
        target = Path(self.status_file)
        target.parent.mkdir(parents=True, exist_ok=True)
        value = dict(service=self.service, pid=os.getpid(), estado=state,
                     actualizado=int(time.time() * 1000), **details)
        temporary = target.with_suffix('.tmp')
        try:
            temporary.write_text(json.dumps(value), encoding='utf8')
            os.replace(temporary, target)
        except OSError as exc:
            print('No se pudo guardar estado local:', type(exc).__name__, flush=True)
