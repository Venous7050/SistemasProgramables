# Proyecto: Cuchara estabilizadora | Equipo 26
# Integrantes: Jorge Juan Antonio Flores Rodríguez (23241113); Brandon Imanol Ramírez López (23241111)
# Objetivo: Registrar movimientos por sesión con consentimiento y respaldos locales.

# ======================================================
# CUCHARA ESTABILIZADORA
# HISTORIAL PERSONALIZADO DE MOVIMIENTOS
# ======================================================

import json
import math
import re
import time
import uuid


class HistorialMovimientos:

    def __init__(self, carpeta, enviar):

        self.carpeta = carpeta

        self.enviar = enviar

        self.pendiente = None

        self.actual = None


    def arm(self, uid, consentimiento):

        self.pendiente = None

        if (
            consentimiento
            and isinstance(uid, str)
            and re.fullmatch(r"[0-9a-f]{32}", uid)
        ):

            self.pendiente = (
                uid,
                time.monotonic() + 35
            )


    def cancelar_pendiente(self):

        self.pendiente = None


    def _iniciar(self, uid, t, ahora):

        sid = uuid.uuid4().hex

        carpeta = self.carpeta / uid / sid

        carpeta.mkdir(
            parents=True,
            exist_ok=True
        )

        self.actual = {

            "uid": uid,

            "sid": sid,

            "carpeta": carpeta,

            "inicio": t["timestamp"],

            "ultimo": t["timestamp"],

            "ultimo_mono": ahora,

            "envio": ahora,

            "n": 0,

            "suma": 0.0,

            "suma2": 0.0,

            "maximo": 0.0,

            "xmin": t["x"],

            "xmax": t["x"],

            "ymin": t["y"],

            "ymax": t["y"],

            "bloque": [],

            "numero": 0

        }

        print("HISTORIAL DE USUARIO INICIADO:", uid)


    def _guardar(self, estado, motivo=""):

        a = self.actual

        if not a:

            return

        ruta = (

            "historial_usuarios/"
            + a["uid"]
            + "/sesiones/"
            + a["sid"]

        )

        n = max(a["n"], 1)

        resumen = {

            "usuario_id": a["uid"],

            "sesion_id": a["sid"],

            "inicio": a["inicio"],

            "ultima_muestra": a["ultimo"],

            "duracion_s": round(

                max(
                    0,
                    a["ultimo"] - a["inicio"]
                ) / 1000,

                2

            ),

            "muestras": a["n"],

            "movimiento_promedio": round(
                a["suma"] / n,
                3
            ),

            "movimiento_rms": round(
                math.sqrt(a["suma2"] / n),
                3
            ),

            "movimiento_maximo": round(
                a["maximo"],
                3
            ),

            "rango_x_grados": round(
                a["xmax"] - a["xmin"],
                3
            ),

            "rango_y_grados": round(
                a["ymax"] - a["ymin"],
                3
            ),

            "estado": estado,

            "motivo": motivo

        }

        # RESPALDO LOCAL

        (a["carpeta"] / "resumen.json").write_text(

            json.dumps(
                resumen,
                ensure_ascii=False,
                indent=2
            ),

            encoding="utf-8"

        )

        # ENVIAR BLOQUES DE MOVIMIENTO A FIREBASE

        if a["bloque"]:

            a["numero"] += 1

            self.enviar(

                ruta + "/bloques/"
                + str(a["numero"]).zfill(6),

                a["bloque"][:]

            )

            a["bloque"].clear()

        self.enviar(
            ruta + "/resumen",
            resumen
        )

        if estado == "finalizada":

            print("HISTORIAL FINALIZADO")

            print(
                "MOVIMIENTO PROMEDIO:",
                resumen["movimiento_promedio"]
            )

            print(
                "MOVIMIENTO MAXIMO:",
                resumen["movimiento_maximo"]
            )

            self.actual = None


    def sample(self, t):

        try:

            ahora = time.monotonic()

            activa = bool(

                t.get("autorizado")

                and t.get("sesion")

                and t.get("comunicacion")

            )

            if self.actual and (

                not activa

                or ahora - self.actual["ultimo_mono"] > 3

            ):

                self._guardar(
                    "finalizada",
                    "fin_o_interrupcion"
                )

            if self.pendiente:

                uid, limite = self.pendiente

                if (
                    ahora > limite
                    or not t.get("comunicacion")
                ):

                    self.pendiente = None

                elif activa and self.actual is None:

                    self._iniciar(
                        uid,
                        t,
                        ahora
                    )

                    self.pendiente = None

            if not activa or not self.actual:

                return

            a = self.actual

            muestra = {

                k: t[k]

                for k in (

                    "timestamp",

                    "x",

                    "y",

                    "movimiento",

                    "servo_x",

                    "servo_y",

                    "pir",

                    "mano"

                )

            }

            # GUARDAR CADA LECTURA LOCALMENTE

            with (
                a["carpeta"] / "lecturas.jsonl"
            ).open("a", encoding="utf-8") as f:

                f.write(

                    json.dumps(
                        muestra,
                        ensure_ascii=False
                    ) + "\n"

                )

            # ANALISIS DE MOVIMIENTOS

            v = float(t["movimiento"])

            a["n"] += 1

            a["suma"] += v

            a["suma2"] += v * v

            a["maximo"] = max(
                a["maximo"],
                v
            )

            a["xmin"] = min(
                a["xmin"],
                t["x"]
            )

            a["xmax"] = max(
                a["xmax"],
                t["x"]
            )

            a["ymin"] = min(
                a["ymin"],
                t["y"]
            )

            a["ymax"] = max(
                a["ymax"],
                t["y"]
            )

            a["ultimo"] = t["timestamp"]

            a["ultimo_mono"] = ahora

            a["bloque"].append(muestra)

            # ENVIAR DATOS CADA 5 SEGUNDOS

            if (

                a["n"] == 1

                or ahora - a["envio"] >= 5

            ):

                self._guardar("activa")

                a["envio"] = ahora

        except Exception as e:

            print("Error historial:", e)
