# NAUTILUS-V6 | ENCABEZADO ACADEMICO
# Institucion: Tecnologico Nacional de Mexico, Campus Leon
# Materia: Sistemas Programables
# Periodo: Agosto - Diciembre 2026
# Proyecto: NAUTILUS-V6
# Equipo: 11
# Integrantes:
#   Gonzalez Valderrama Carla Navil
#   Torres Juarez Fabian
#   Campos Govea Johan Yohed
# Archivo: servidor/nautilus_server/application/adapters/vision/mjpeg_output.py

"""Servidor MJPEG de SOLO LECTURA para vista del navegador.

Escucha exclusivamente en loopback: Node.js es el proxy para el panel.
No publica MQTT ni modifica actuadores.
"""
import json
import threading
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer


class VisionStream:
    def __init__(self, port=8090):
        self.port = int(port)
        self._lock = threading.Lock()
        self._frame = None
        self._seq = 0
        self._updated = 0
        self._detections = 0
        self._best_conf = None
        self._decision = None
        self._httpd = None
        self._thread = None

    def publish(self, jpeg, detections=0, best_conf=None, decision=None):
        if not isinstance(jpeg, bytes) or not jpeg:
            raise ValueError("Se requiere un fotograma JPEG")
        with self._lock:
            self._frame = jpeg
            self._seq += 1
            self._updated = time.time()
            self._detections = int(detections)
            self._best_conf = float(best_conf) if best_conf is not None else None
            self._decision = decision

    def status(self):
        with self._lock:
            age = time.time() - self._updated if self._updated else None
            return {"active": age is not None and age < 3.0,
                    "ageSeconds": round(age, 2) if age is not None else None,
                    "detections": self._detections if age is not None and age < 3.0 else 0,
                    "bestConfidence": self._best_conf if age is not None and age < 3.0 else None,
                    "autonomia": self._decision if age is not None and age < 3.0 else None}

    def start(self):
        owner = self
        class Handler(BaseHTTPRequestHandler):
            protocol_version = "HTTP/1.1"
            def log_message(self, *_):
                pass
            def do_GET(self):
                if self.path == "/status":
                    body = json.dumps(owner.status()).encode("utf-8")
                    self.send_response(200)
                    self.send_header("Content-Type", "application/json; charset=utf-8")
                    self.send_header("Cache-Control", "no-store")
                    self.send_header("Content-Length", str(len(body)))
                    self.end_headers()
                    self.wfile.write(body)
                elif self.path == "/stream":
                    self.send_response(200)
                    self.send_header("Content-Type", "multipart/x-mixed-replace; boundary=frame")
                    self.send_header("Cache-Control", "no-store")
                    self.end_headers()
                    last_seq = -1
                    try:
                        while True:
                            with owner._lock:
                                seq, jpeg, updated = owner._seq, owner._frame, owner._updated
                            if jpeg is not None and seq != last_seq and time.time() - updated < 3.0:
                                self.wfile.write(b"--frame\r\nContent-Type: image/jpeg\r\nContent-Length: " + str(len(jpeg)).encode() + b"\r\n\r\n")
                                self.wfile.write(jpeg)
                                self.wfile.write(b"\r\n")
                                self.wfile.flush()
                                last_seq = seq
                            time.sleep(0.08)
                    except (BrokenPipeError, ConnectionResetError, OSError):
                        return
                else:
                    self.send_error(404)
        self._httpd = ThreadingHTTPServer(("127.0.0.1", self.port), Handler)
        self._httpd.daemon_threads = True
        self._thread = threading.Thread(target=self._httpd.serve_forever, name="VisionMJPEG", daemon=True)
        self._thread.start()

    def close(self):
        if self._httpd:
            self._httpd.shutdown()
            self._httpd.server_close()
