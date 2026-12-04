# PROYECTO: MotoSOS
# MATERIA: Sistemas Programables
# INTEGRANTES:
# Alan Mauricio Martínez Coronado — 23240005
# Emmanuel Alejandro García Silva — 23240007
# Cristobal Guerrero Fernandez — 23240014
# OBJETIVO: Implementar command requests en Servidor\servidor.
"""Solicitudes web autenticadas -> contrato RTDB existente -> MQTT.

No confirma ejecución física. PUBLICADO_MQTT significa PUBACK del broker.
El consumidor reclama cada UUID mediante transaction y nunca reproduce un ON
vencido, ni vuelve a publicar una solicitud que quedó PROCESANDO tras un corte.
"""
import math
import threading
import time
import uuid

from firebase_admin import auth


class SolicitudRechazada(Exception):
    def __init__(self, codigo, mensaje):
        self.codigo = codigo
        super().__init__(mensaje)


class ProcesadorSolicitudes:
    def __init__(self, raiz, publicar, topicos, bloqueo=None, obtener_usuario=None, reloj=None):
        self.raiz = raiz
        self.publicar = publicar
        self.topicos = topicos
        self.bloqueo = bloqueo or threading.RLock()
        self.obtener_usuario = obtener_usuario or auth.get_user
        self.reloj = reloj or (lambda: int(time.time() * 1000))
        self.instancia = uuid.uuid4().hex
        self.contexto_actual = None

    def _validar_prealerta(self, ahora, valor):
        telemetria = self.raiz.child("telemetria_actual").get() or {}
        fecha = telemetria.get("ultima_actualizacion", 0)
        estado_alerta = telemetria.get("estado_alerta")
        estado_emergencia = telemetria.get("estado_emergencia")
        prealerta_activa = (
            estado_alerta == "ALERTA_PENDIENTE"
            or estado_emergencia in ("IMPACTO_DETECTADO", "PREALERTA")
        )
        if (valor != "ON" or not prealerta_activa
                or telemetria.get("emergencia_confirmada") is True
                or estado_emergencia in ("CONFIRMADA", "NOTIFICADA")
                or not isinstance(fecha, (int, float))
                or not math.isfinite(fecha) or not -5000 <= ahora - fecha <= 15000):
            raise SolicitudRechazada("failed-precondition", "No existe una prealerta vigente para cancelar.")

    def _validar(self, uid, solicitud):
        ahora = self.reloj()
        comando, valor = solicitud.get("comando"), solicitud.get("valor")
        if comando not in self.topicos or valor not in ("ON", "OFF"):
            raise SolicitudRechazada("invalid-argument", "Comando o valor inválido.")
        creado, vence = solicitud.get("timestamp"), solicitud.get("expira_en")
        if (not isinstance(creado, (int, float)) or isinstance(creado, bool)
                or not isinstance(vence, (int, float)) or isinstance(vence, bool)
                or not math.isfinite(creado) or not math.isfinite(vence)
                or creado > ahora + 5000 or vence > creado + 20000):
            raise SolicitudRechazada("invalid-argument", "Vigencia de solicitud inválida.")
        if vence <= ahora or creado < ahora - 20000:
            raise SolicitudRechazada("deadline-exceeded", "La solicitud venció y no fue publicada.")

        usuario = self.obtener_usuario(uid)
        perfil = self.raiz.child("usuarios").child(uid).get() or {}
        claims = usuario.custom_claims or {}
        version = perfil.get('version_sesion', 0)
        version_claim = claims.get('motosos_session_version', 0)
        if (usuario.disabled or perfil.get("activo") is not True
                or perfil.get('acceso_bloqueado') is True
                or version != version_claim
                or claims.get("motosos_active") is not True
                or not ((claims.get("motosos_admin") is True and perfil.get('rol') == 'admin')
                        or perfil.get("permisos", {}).get("enviar_comandos") is True)):
            raise SolicitudRechazada("permission-denied", "La cuenta no tiene permiso para enviar comandos.")

        if comando == "cancelar":
            self._validar_prealerta(ahora, valor)

    def _limitar(self, uid):
        permitido = False
        ahora = self.reloj()

        def actualizar(actual):
            nonlocal permitido
            actual = actual or {}
            if ahora - actual.get("windowStart", 0) >= 60000:
                permitido = True
                return {"windowStart": ahora, "count": 1}
            permitido = actual.get("count", 0) < 30
            if not permitido:
                return actual
            return {"windowStart": actual.get("windowStart", ahora), "count": actual.get("count", 0) + 1}

        self.raiz.child("limites_funciones").child(uid).child("procesarComando").transaction(actualizar)
        if not permitido:
            raise SolicitudRechazada("resource-exhausted", "Demasiadas solicitudes. Espera un minuto.")

    def procesar(self, uid, request_id, datos):
        if not isinstance(datos, dict) or datos.get("estado") != "PENDIENTE":
            return
        referencia = self.raiz.child("solicitudes_comando").child(uid).child(request_id)
        intento = uuid.uuid4().hex

        def reclamar(actual):
            if not isinstance(actual, dict) or actual.get("estado") != "PENDIENTE":
                return actual
            return {**actual, "estado": "PROCESANDO", "bridge_id": self.instancia, "claim_id": intento, "recibido": self.reloj()}

        try:
            solicitud = referencia.transaction(reclamar)
            if not isinstance(solicitud, dict) or solicitud.get("claim_id") != intento or solicitud.get("estado") != "PROCESANDO":
                return
            print(f"[CONTROL {request_id}] Firebase recibido", flush=True)
            self._validar(uid, solicitud)
            self._limitar(uid)
            with self.bloqueo:
                ahora_envio = self.reloj()
                if ahora_envio >= solicitud['expira_en']:
                    raise SolicitudRechazada('deadline-exceeded', 'La solicitud venció antes del envío MQTT.')
                comando, valor = solicitud["comando"], solicitud["valor"]
                if comando == "cancelar":
                    self._validar_prealerta(ahora_envio, valor)
                self.contexto_actual = {
                    "uid": uid,
                    "request_id": request_id,
                    "solicitud": solicitud,
                }
                try:
                    publicado = self.publicar(comando, valor)
                finally:
                    self.contexto_actual = None
                if not publicado:
                    raise SolicitudRechazada("mqtt-unavailable", "No se confirmó la publicación MQTT. No se reintentó automáticamente.")
            resultado = {"estado": "PUBLICADO_MQTT", "topico": self.topicos[comando], "finalizado": self.reloj(), "mensaje": "El broker recibió la publicación; sin confirmación física del ESP32."}
            referencia.update(resultado)
            print(f"[CONTROL {request_id}] PUBLICADO_MQTT {self.topicos[comando]} {valor}", flush=True)
            self._auditar(uid, request_id, solicitud, resultado)
        except SolicitudRechazada as exc:
            resultado = {"estado": "EXPIRADO" if exc.codigo == "deadline-exceeded" else "ERROR" if exc.codigo == "mqtt-unavailable" else "RECHAZADO", "codigo": exc.codigo, "mensaje": str(exc), "finalizado": self.reloj()}
            referencia.update(resultado)
            print(f"[CONTROL {request_id}] {resultado['estado']} {exc.codigo}", flush=True)
            self._auditar(uid, request_id, datos, resultado)
        except Exception as exc:
            # Never retry an ambiguous publish after a process/network failure.
            print(f"[CONTROL {request_id}] Error de infraestructura: {type(exc).__name__}", flush=True)
            try:
                referencia.update({"estado": "ERROR", "codigo": "bridge-error", "finalizado": self.reloj(), "mensaje": "El puente no pudo confirmar el envío. Revisa sus logs antes de reintentar."})
            except Exception:
                pass

    def _auditar(self, uid, request_id, solicitud, resultado):
        try:
            self.raiz.child("auditoria").push({"timestamp": self.reloj(), "actor_uid": uid, "accion": "SOLICITAR_COMANDO", "resultado": "OK" if resultado["estado"] == "PUBLICADO_MQTT" else "ERROR", "detalles": {"requestId": request_id, "command": solicitud.get("comando"), "value": solicitud.get("valor"), "estado": resultado["estado"]}})
        except Exception as exc:
            print(f"[CONTROL {request_id}] Auditoría pendiente: {type(exc).__name__}", flush=True)

    def recibir(self, evento):
        if evento.event_type not in ("put", "patch"):
            return
        partes = evento.path.strip("/").split("/") if evento.path != "/" else []
        datos = evento.data
        if not partes and isinstance(datos, dict):
            for uid, solicitudes in datos.items():
                if isinstance(solicitudes, dict):
                    for request_id, solicitud in solicitudes.items():
                        self.procesar(uid, request_id, solicitud)
        elif len(partes) == 1 and isinstance(datos, dict):
            for request_id, solicitud in datos.items():
                self.procesar(partes[0], request_id, solicitud)
        elif len(partes) == 2:
            self.procesar(partes[0], partes[1], datos)
