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
# Archivo: interfaz/Servidor/ia_firebase.py

"""Cliente para el módulo IA: guarda cada evento pendiente antes de enviarlo a Node."""
import json
import os
from pathlib import Path
import sqlite3
import time
from urllib.request import Request, urlopen
from uuid import uuid4


class RegistroIA:
    def __init__(self, url=None, token=None, archivo=None):
        self.url = url or os.environ.get("NAUTILUS_WEB_URL", "http://127.0.0.1:8081")
        self.token = token or os.environ.get("NAUTILUS_IA_TOKEN", "")
        if len(self.token) < 32:
            raise ValueError("Configura NAUTILUS_IA_TOKEN con el mismo valor privado de Node.js")
        path = Path(archivo or Path.home() / ".nautilus" / "decisiones-pendientes.sqlite3")
        path.parent.mkdir(parents=True, exist_ok=True)
        self.db = sqlite3.connect(path)
        self.db.execute("CREATE TABLE IF NOT EXISTS pendientes (id TEXT PRIMARY KEY, payload TEXT NOT NULL)")
        self.db.commit()

    def registrar(self, accion, motivo, modelo, severidad="info", confianza=None):
        evento = dict(id=uuid4().hex, timestampEvento=int(time.time() * 1000),
                      accion=accion, motivo=motivo, modelo=modelo,
                      severidad=severidad, confianza=confianza)
        payload = json.dumps(evento, ensure_ascii=False, allow_nan=False)
        self.db.execute("INSERT INTO pendientes VALUES (?, ?)", (evento["id"], payload))
        self.db.commit()
        return evento["id"]

    def reenviar_pendientes(self):
        enviados = 0
        for event_id, payload in self.db.execute("SELECT id, payload FROM pendientes ORDER BY rowid").fetchall():
            request = Request(self.url.rstrip("/") + "/api/ia/decisiones",
                              data=payload.encode("utf-8"), method="POST",
                              headers={"Authorization": "Bearer " + self.token,
                                       "Content-Type": "application/json"})
            # Un error conserva el evento en disco. El bucle de Python debe reintentar.
            with urlopen(request, timeout=15) as response:
                result = json.load(response)
                if result.get("guardada") is not True:
                    raise RuntimeError("Node.js no confirmó el guardado")
            self.db.execute("DELETE FROM pendientes WHERE id = ?", (event_id,))
            self.db.commit()
            enviados += 1
        return enviados

    def close(self):
        self.db.close()
