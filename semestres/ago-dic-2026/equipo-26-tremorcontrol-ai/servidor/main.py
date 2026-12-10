# Proyecto: Cuchara estabilizadora | Equipo 26
# Integrantes: Jorge Juan Antonio Flores Rodríguez (23241113); Brandon Imanol Ramírez López (23241111)
# Objetivo: Servidor web, puente USB serial, autorización facial y registro Firebase.

# ======================================================
# CUCHARA ESTABILIZADORA - SERVIDOR PRINCIPAL
# EQUIPO 26 - SISTEMAS PROGRAMABLES
# ======================================================

import base64
import hmac
import json
import math
import queue
import threading
import time
import uuid
import urllib.request

from pathlib import Path

from http.server import (
    BaseHTTPRequestHandler,
    ThreadingHTTPServer
)

from rostros import Rostros
from historial import HistorialMovimientos

# ======================================================
# RUTAS
# ======================================================

BASE = Path(__file__).resolve().parent

PRIVADO = BASE / "privado"

PRIVADO.mkdir(
    parents=True,
    exist_ok=True
)

WEB = BASE.parent / "interfaz" / "index.html"

CONFIG = json.loads(
    (BASE / "config.json").read_text(
        encoding="utf-8-sig"
    )
)

# ======================================================
# CONVERSION JSON
# ======================================================

def json_default(valor):

    if hasattr(valor, "item"):

        return valor.item()

    raise TypeError(
        "Tipo no serializable: "
        + type(valor).__name__
    )


def convertir_json(datos):

    return json.loads(
        json.dumps(
            datos,
            default=json_default,
            allow_nan=False
        )
    )

# ======================================================
# SISTEMA PRINCIPAL
# ======================================================

class TremorControl:

    def __init__(self):

        self.lock = threading.RLock()

        self.operation_lock = threading.Lock()

        self.serial = None

        self.serial_ok = False

        self.firebase = None

        self.firebase_ok = False

        self.latest = {}

        self.last = 0

        self.last_cloud = 0

        self.eventos = []

        self.camera_touched = False

        self.cloud_queue = queue.Queue(
            maxsize=500
        )

        self.opener = urllib.request.build_opener(
            urllib.request.ProxyHandler({})
        )

        self.face = Rostros(

            BASE,

            "esp32_cam",

            float(
                CONFIG.get(
                    "face_threshold",
                    0.50
                )
            ),

            self.request_image
        )

        self.historial = HistorialMovimientos(

            PRIVADO / "historial",

            self.enqueue
        )

    # ==================================================
    # COLA FIREBASE
    # ==================================================

    def enqueue(self, ruta, datos):

        try:

            self.cloud_queue.put_nowait(
                (
                    ruta,
                    convertir_json(datos)
                )
            )

        except queue.Full:

            print("COLA_FIREBASE_LLENA")

        except Exception as error:

            print("ERROR_JSON:", error)

    # ==================================================
    # EVENTOS
    # ==================================================

    def evento(self, tipo, **datos):

        evento = {

            "id": uuid.uuid4().hex,

            "tipo": tipo,

            "timestamp": int(
                time.time() * 1000
            ),

            **datos
        }

        with self.lock:

            self.eventos.append(evento)

            self.eventos = self.eventos[-100:]

        self.enqueue(
            "eventos/" + evento["id"],
            evento
        )

    # ==================================================
    # ESTADO
    # ==================================================

    def snapshot(self):

        with self.lock:

            return {

                "telemetria": self.latest.copy(),

                "en_linea": (
                    self.serial_ok
                    and time.monotonic() - self.last < 3
                ),

                "serial": self.serial_ok,

                "firebase": self.firebase_ok,

                "demo": False,

                "eventos": self.eventos[-20:]
            }

    # ==================================================
    # TELEMETRIA
    # ==================================================

    def telemetria(self, datos):

        requeridos = [

            "x",
            "y",
            "movimiento",
            "servo_x",
            "servo_y",
            "distancia",
            "estado",
            "comunicacion",
            "autorizado",
            "sesion",
            "pir",
            "mano"
        ]

        if not all(
            k in datos
            for k in requeridos
        ):

            return

        for k in (
            "x",
            "y",
            "movimiento",
            "servo_x",
            "servo_y",
            "distancia"
        ):

            if not isinstance(
                datos[k],
                (int, float)
            ):

                return

            if not math.isfinite(datos[k]):

                return

        datos["timestamp"] = int(
            time.time() * 1000
        )

        with self.lock:

            anterior = self.latest

            self.latest = datos

            self.last = time.monotonic()

            enviar = (
                self.last - self.last_cloud >= 1

                or anterior.get("estado")
                != datos["estado"]
            )

            if enviar:

                self.last_cloud = self.last

            try:

                self.historial.sample(datos.copy())

            except Exception as error:

                print("ERROR_HISTORIAL:", error)

        if enviar:

            self.enqueue(
                "estado_actual",
                datos
            )

            self.enqueue(
                "lecturas/" + uuid.uuid4().hex,
                datos
            )

        if anterior.get("estado") != datos["estado"]:

            self.evento(
                "estado",
                estado=datos["estado"],
                autorizado=datos["autorizado"],
                sesion=datos["sesion"]
            )

    # ==================================================
    # COMUNICACION SERIAL
    # ==================================================

    def run_serial(self):

        import serial

        while True:

            port = None

            try:

                port = serial.Serial(

                    port=None,

                    baudrate=int(
                        CONFIG.get(
                            "serial_baud",
                            115200
                        )
                    ),

                    timeout=0.2,

                    write_timeout=1,

                    dsrdtr=False,

                    rtscts=False
                )

                port.port = CONFIG.get(
                    "serial_port",
                    "COM6"
                )

                port.dtr = False
                port.rts = False

                port.open()

                with self.lock:

                    self.serial = port

                    self.serial_ok = True

                print("==============================")
                print("ESP32 CONECTADA:", port.port)
                print("==============================")

                buffer = b""

                while True:

                    fragmento = port.read(
                        max(
                            1,
                            min(
                                port.in_waiting,
                                4096
                            )
                        )
                    )

                    buffer += fragmento

                    while b"\n" in buffer:

                        linea, buffer = buffer.split(
                            b"\n",
                            1
                        )

                        indice = linea.find(
                            b"TC_DATA,"
                        )

                        if indice < 0:

                            continue

                        try:

                            datos = json.loads(
                                linea[indice + 8:]
                            )

                            self.telemetria(datos)

                        except Exception as error:

                            print(
                                "ERROR_TELEMETRIA:",
                                error
                            )

                    if len(buffer) > 16000:

                        buffer = b""

                    with self.lock:

                        if (
                            self.latest
                            and time.monotonic() - self.last > 3
                        ):

                            t = self.latest.copy()

                            t["comunicacion"] = False

                            self.historial.sample(t)

            except Exception as error:

                print("ERROR_SERIAL:", error)

            finally:

                with self.lock:

                    self.serial = None

                    self.serial_ok = False

                    if self.latest:

                        t = self.latest.copy()

                        t["comunicacion"] = False

                        self.historial.sample(t)

                if port is not None:

                    try:

                        port.close()

                    except Exception:

                        pass

            time.sleep(2)

    # ==================================================
    # CAMARA WIFI
    # ==================================================

    def camera_get(
        self,
        ruta,
        timeout=20
    ):

        url = CONFIG["camera_url"].rstrip("/")

        req = urllib.request.Request(

            url + ruta,

            headers={

                "X-TC-Camera":
                    CONFIG["camera_token"]

            }
        )

        with self.opener.open(

            req,

            timeout=timeout

        ) as respuesta:

            datos = respuesta.read(120001)

            if len(datos) > 120000:

                raise RuntimeError(
                    "Imagen demasiado grande"
                )

            return datos

    def require_idle(self):

        estado = self.snapshot()

        t = estado["telemetria"]

        if not estado["en_linea"]:

            raise RuntimeError(
                "ESP32 sin conexion"
            )

        if (
            t.get("autorizado")
            or t.get("sesion")
        ):

            raise RuntimeError(
                "Finaliza la sesion para usar la camara"
            )

    def request_image(self):

        self.require_idle()

        self.camera_touched = True

        imagen = self.camera_get(
            "/frame"
        )

        if not imagen.startswith(b"\xff\xd8"):

            raise RuntimeError(
                "JPEG incorrecto"
            )

        if not imagen.endswith(b"\xff\xd9"):

            raise RuntimeError(
                "JPEG incompleto"
            )

        return imagen

    def close_camera(self):

        if not self.camera_touched:

            return

        self.camera_get(
            "/close",
            timeout=6
        )

        self.camera_touched = False

        # Esperar telemetria nueva del MPU
        # despues de cerrar la camara.

        cierre = time.monotonic()

        limite = cierre + 5

        while time.monotonic() < limite:

            with self.lock:

                if (
                    self.last > cierre

                    and self.latest.get(
                        "comunicacion"
                    )
                ):

                    return

            time.sleep(0.05)

        raise RuntimeError(
            "El MPU no se recupero despues de cerrar la camara"
        )

    # ==================================================
    # AUTORIZACION
    # ==================================================

    def command(
        self,
        cmd,
        uid=None,
        consentimiento=False
    ):

        if cmd == "ARM":

            self.require_idle()

            self.close_camera()

        with self.lock:

            if (
                not self.serial_ok

                or self.serial is None
            ):

                raise RuntimeError(
                    "Puerto serial desconectado"
                )

            if cmd == "ARM":

                if (
                    not self.latest.get(
                        "comunicacion"
                    )

                    or time.monotonic() - self.last > 1
                ):

                    raise RuntimeError(
                        "MPU sin comunicacion"
                    )

                self.historial.arm(
                    uid,
                    consentimiento
                )

            elif cmd == "END":

                self.historial.cancelar_pendiente()

            else:

                raise ValueError(
                    "Comando incorrecto"
                )

            enviado = time.monotonic()

            try:

                self.serial.write(
                    (
                        "TC," + cmd + "\n"
                    ).encode()
                )

            except Exception:

                self.historial.cancelar_pendiente()

                raise

        print("COMANDO ENVIADO:", cmd)

        # Verificar confirmacion real de la ESP32.
        # No basta con mostrar autorizado en la web.

        limite = time.monotonic() + 4

        while time.monotonic() < limite:

            with self.lock:

                t = self.latest

                if self.last > enviado:

                    if (

                        cmd == "ARM"

                        and t.get("autorizado")

                        and t.get("sesion")

                        and t.get("servos_activos")

                    ):

                        self.evento(
                            "acceso_permitido",
                            usuario_id=uid
                        )

                        return {

                            "mensaje":
                                "Autorizado. Estabilizacion activa."

                        }

                    if (

                        cmd == "END"

                        and not t.get("autorizado")

                        and not t.get("sesion")

                    ):

                        return {

                            "mensaje":
                                "Sesion finalizada"

                        }

            time.sleep(0.05)

        raise RuntimeError(
            "La ESP32 no confirmo el comando. Revisa el MPU y el PWM."
        )

    # ==================================================
    # GUARDAR FOTO
    # ==================================================

    def guardar_foto(
        self,
        uid,
        nombre,
        foto_id,
        tipo
    ):

        if tipo == "registro":

            archivo = (

                PRIVADO
                / "rostros"
                / uid
                / "rostro.jpg"

            )

            ruta = "usuarios/" + uid

        else:

            archivo = (

                PRIVADO
                / "capturas"
                / (foto_id + ".jpg")

            )

            ruta = "capturas/" + foto_id

        datos = {

            "usuario_id": uid,

            "nombre": nombre,

            "timestamp": int(
                time.time() * 1000
            ),

            "tipo": tipo,

            "mime": "image/jpeg",

            "foto_base64": base64.b64encode(
                archivo.read_bytes()
            ).decode("ascii")
        }

        if self.firebase is None:

            self.enqueue(ruta, datos)

            return False

        try:

            self.firebase.child(
                ruta
            ).set(datos)

            return True

        except Exception as error:

            print("ERROR_FOTO_FIREBASE:", error)

            self.enqueue(ruta, datos)

            return False

    # ==================================================
    # FIREBASE
    # ==================================================

    def run_firebase(self):

        import firebase_admin

        from firebase_admin import db

        while self.firebase is None:

            try:

                if not firebase_admin._apps:

                    firebase_admin.initialize_app(

                        options={

                            "databaseURL":
                                CONFIG["firebase_url"],

                            "httpTimeout": 10

                        }
                    )

                self.firebase = db.reference(
                    "tremorcontrol/equipo26"
                )

                print("FIREBASE CONFIGURADO")

            except Exception as error:

                print("FIREBASE_ERROR:", error)

                time.sleep(10)

        while True:

            ruta, datos = self.cloud_queue.get()

            try:

                self.firebase.child(
                    ruta
                ).set(datos)

                self.firebase_ok = True

            except Exception as error:

                self.firebase_ok = False

                print("FIREBASE_ERROR:", error)

                self.enqueue(ruta, datos)

                time.sleep(5)

    # ==================================================
    # INICIO DE HILOS
    # ==================================================

    def start(self):

        threading.Thread(
            target=self.run_serial,
            daemon=True
        ).start()

        threading.Thread(
            target=self.run_firebase,
            daemon=True
        ).start()

# ======================================================
# INSTANCIA
# ======================================================

sistema = TremorControl()

# ======================================================
# SERVIDOR HTTP
# ======================================================

class Handler(BaseHTTPRequestHandler):

    def auth(self):

        clave = (

            "admin:"
            + CONFIG["admin_password"]

        ).encode()

        esperado = (

            "Basic "
            + base64.b64encode(
                clave
            ).decode()

        )

        recibido = self.headers.get(
            "Authorization",
            ""
        )

        if hmac.compare_digest(
            esperado,
            recibido
        ):

            return True

        self.send_response(401)

        self.send_header(
            "WWW-Authenticate",
            'Basic realm="Cuchara estabilizadora local"'
        )

        self.end_headers()

        return False

    def enviar(
        self,
        contenido,
        tipo,
        codigo=200
    ):

        self.send_response(codigo)

        self.send_header(
            "Content-Type",
            tipo
        )

        self.send_header(
            "Content-Length",
            str(len(contenido))
        )

        self.send_header(
            "Cache-Control",
            "no-store"
        )

        self.end_headers()

        self.wfile.write(contenido)

    def responder(
        self,
        datos,
        codigo=200
    ):

        datos = json.dumps(

            datos,

            ensure_ascii=False,

            default=json_default,

            allow_nan=False

        ).encode("utf-8")

        self.enviar(

            datos,

            "application/json; charset=utf-8",

            codigo
        )

    # ==================================================
    # GET
    # ==================================================

    def do_GET(self):

        if not self.auth():

            return

        try:

            if self.path == "/":

                self.enviar(

                    WEB.read_bytes(),

                    "text/html; charset=utf-8"
                )

            elif self.path == "/api/estado":

                self.responder(
                    sistema.snapshot()
                )

            elif self.path.startswith("/api/foto/"):

                foto_id = self.path.split("/")[-1]

                if (

                    len(foto_id) != 32

                    or any(
                        c not in "0123456789abcdef"
                        for c in foto_id
                    )

                ):

                    raise ValueError(
                        "ID incorrecto"
                    )

                archivo = (

                    PRIVADO
                    / "rostros"
                    / foto_id
                    / "rostro.jpg"

                )

                if not archivo.exists():

                    archivo = (

                        PRIVADO
                        / "capturas"
                        / (foto_id + ".jpg")

                    )

                self.enviar(
                    archivo.read_bytes(),
                    "image/jpeg"
                )

            else:

                self.responder(
                    {"error": "No encontrado"},
                    404
                )

        except Exception as error:

            self.responder(
                {"error": str(error)},
                400
            )

    # ==================================================
    # POST
    # ==================================================

    def do_POST(self):

        if not self.auth():

            return

        try:

            if not self.headers.get(
                "Content-Type",
                ""
            ).startswith("application/json"):

                raise ValueError("Solicitud invalida")

            longitud = int(
                self.headers.get(
                    "Content-Length",
                    0
                )
            )

            if longitud > 65536:

                raise ValueError(
                    "Solicitud demasiado grande"
                )

            datos = json.loads(
                self.rfile.read(longitud)
                or b"{}"
            )

            with sistema.operation_lock:

                # ======================================
                # CAMARA EN TIEMPO REAL
                # ======================================

                if self.path == "/api/camara/preview":

                    sistema.require_idle()

                    resultado = sistema.face.preview()

                    resultado = convertir_json(
                        resultado
                    )

                elif self.path == "/api/camara/cerrar":

                    sistema.close_camera()

                    sistema.face.clear_preview()

                    resultado = {

                        "mensaje": "Camara cerrada"

                    }

                # ======================================
                # REGISTRAR PERSONA
                # ======================================

                elif self.path == "/api/registrar":

                    sistema.require_idle()

                    if datos.get(
                        "consentimiento"
                    ) is not True:

                        raise ValueError(
                            "Se requiere consentimiento"
                        )

                    nombre = str(
                        datos.get(
                            "nombre",
                            ""
                        )
                    ).strip()

                    uid = sistema.face.registrar(

                        nombre,

                        datos.get("frame_id")
                    )

                    sistema.close_camera()

                    guardado = False

                    if datos.get("firebase") is True:

                        guardado = sistema.guardar_foto(

                            uid,

                            nombre,

                            uid,

                            "registro"
                        )

                    sistema.evento(
                        "registro_rostro",
                        usuario_id=uid
                    )

                    resultado = {

                        "id": uid,

                        "foto_id": uid,

                        "firebase_guardado":
                            guardado,

                        "mensaje":
                            "Usuario registrado correctamente"
                    }

                # ======================================
                # RECONOCIMIENTO FACIAL
                # ======================================

                elif self.path == "/api/reconocer":

                    sistema.require_idle()

                    if datos.get(
                        "consentimiento"
                    ) is not True:

                        raise ValueError(
                            "Se requiere consentimiento facial"
                        )

                    resultado = sistema.face.reconocer(

                        guardar=(
                            datos.get(
                                "guardar"
                            ) is True
                        ),

                        frame_id=datos.get(
                            "frame_id"
                        )
                    )

                    resultado = convertir_json(
                        resultado
                    )

                    sistema.close_camera()

                    if resultado.get("match"):

                        confirmacion = sistema.command(

                            "ARM",

                            resultado["id"],

                            datos.get(
                                "guardar_movimiento"
                            ) is True
                        )

                        resultado.update(
                            confirmacion
                        )

                        if (

                            resultado.get("foto_id")

                            and datos.get(
                                "firebase"
                            ) is True

                        ):

                            resultado[
                                "firebase_guardado"
                            ] = sistema.guardar_foto(

                                resultado["id"],

                                resultado["nombre"],

                                resultado["foto_id"],

                                "sesion"
                            )

                    else:

                        resultado["mensaje"] = (
                            "ACCESO DENEGADO"
                        )

                        sistema.evento(
                            "acceso_denegado"
                        )

                # ======================================
                # AUTORIZACION MANUAL
                # ======================================

                elif self.path == "/api/manual":

                    resultado = sistema.command(
                        "ARM"
                    )

                    sistema.face.clear_preview()

                # ======================================
                # FINALIZAR
                # ======================================

                elif self.path == "/api/terminar":

                    resultado = sistema.command(
                        "END"
                    )

                    sistema.face.clear_preview()

                else:

                    self.responder(
                        {"error": "Ruta no encontrada"},
                        404
                    )

                    return

            self.responder(
                resultado
            )

        except Exception as error:

            print("ERROR_WEB:", error)

            self.responder(
                {"error": str(error)},
                400
            )

    def log_message(self, formato, *args):

        pass

# ======================================================
# ARRANQUE
# ======================================================

if __name__ == "__main__":

    clave = CONFIG.get("admin_password", "")

    if len(clave) < 10 or clave == "CAMBIAR":

        raise SystemExit(
            "Configura la contraseña de administrador"
        )

    servidor = ThreadingHTTPServer(
        ("127.0.0.1", 8000),
        Handler
    )

    sistema.start()

    print("==============================")
    print("     CUCHARA ESTABILIZADORA")
    print("     SERVIDOR WEB ACTIVO")
    print("==============================")
    print("http://127.0.0.1:8000")
    print("==============================")

    try:

        servidor.serve_forever()

    except KeyboardInterrupt:

        print("DETENIENDO SERVIDOR")

    finally:

        try:

            sistema.command("END")

        except Exception:

            pass

        servidor.server_close()
