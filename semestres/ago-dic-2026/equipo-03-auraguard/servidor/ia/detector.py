# ============================================
# Proyecto:  AuraGuard - Sistema de Seguridad Transportable
# Archivo:   ia/detector.py
# Objetivo:  Deteccion de personas, reconocimiento facial LBPH y entrenamiento dinamico.
# Equipo:    Equipo 03 - Andre (23240369), Victor (23240496)
# ============================================

import json
import os
import cv2
import numpy as np


class Detector:
    def __init__(self, dir_modelos, umbral=0.6, umbral_facial=62.0):
        self.dir_modelos = dir_modelos
        self.umbral = umbral
        self.umbral_facial = umbral_facial

        self.face_cascade = cv2.CascadeClassifier(
            cv2.data.haarcascades + "haarcascade_frontalface_default.xml"
        )
        self.body_cascade = cv2.CascadeClassifier(
            cv2.data.haarcascades + "haarcascade_fullbody.xml"
        )

        proto = os.path.join(dir_modelos, "MobileNetSSD_deploy.prototxt")
        model = os.path.join(dir_modelos, "MobileNetSSD_deploy.caffemodel")
        if os.path.isfile(proto) and os.path.isfile(model):
            self.net = cv2.dnn.readNetFromCaffe(proto, model)
            self.modo = "ssd"
        else:
            self.net = None
            self.modo = "haar"

        self.reconocedor = None
        self.etiquetas = {}
        self.cargar_modelo_facial()

    def _normalizar_rostro(self, recorte_gris):
        """Redimensiona a 200x200 y ecualiza el contraste para compensar cambios de luz."""
        res = cv2.resize(recorte_gris, (200, 200))
        return cv2.equalizeHist(res)

    def cargar_modelo_facial(self):
        ruta_yml = os.path.join(self.dir_modelos, "modelo_facial.yml")
        ruta_json = os.path.join(self.dir_modelos, "etiquetas_faciales.json")
        if os.path.isfile(ruta_yml) and os.path.isfile(ruta_json) and hasattr(cv2, "face"):
            try:
                rec = cv2.face.LBPHFaceRecognizer_create()
                rec.read(ruta_yml)
                with open(ruta_json, "r", encoding="utf-8") as f:
                    self.etiquetas = json.load(f)
                self.reconocedor = rec
                return True
            except Exception:
                pass
        self.reconocedor = None
        self.etiquetas = {}
        return False

    def extraer_rostro_gray(self, img):
        """Devuelve (rostro_200x200_ecualizado, (x, y, w, h)) del rostro mas grande o (None, None)."""
        gris = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)
        caras = self.face_cascade.detectMultiScale(
            gris, scaleFactor=1.15, minNeighbors=6, minSize=(60, 60)
        )
        if len(caras) == 0:
            return None, None
        x, y, w, h = max(caras, key=lambda c: c[2] * c[3])
        recorte = self._normalizar_rostro(gris[y : y + h, x : x + w])
        return recorte, (int(x), int(y), int(w), int(h))

    def entrenar_y_recargar(self, dir_autorizados):
        """Reentrena el modelo LBPH con todas las carpetas activas en autorizados/."""
        os.makedirs(self.dir_modelos, exist_ok=True)
        ruta_yml = os.path.join(self.dir_modelos, "modelo_facial.yml")
        ruta_json = os.path.join(self.dir_modelos, "etiquetas_faciales.json")

        rostros = []
        ids = []
        etiquetas = {}
        id_actual = 0

        if os.path.isdir(dir_autorizados):
            for nombre in sorted(os.listdir(dir_autorizados)):
                carpeta = os.path.join(dir_autorizados, nombre)
                if not os.path.isdir(carpeta):
                    continue
                archivos = [
                    f for f in sorted(os.listdir(carpeta))
                    if f.lower().endswith((".jpg", ".jpeg", ".png"))
                ]
                if not archivos:
                    continue
                etiquetas[str(id_actual)] = nombre
                for arch in archivos:
                    im = cv2.imread(os.path.join(carpeta, arch), cv2.IMREAD_GRAYSCALE)
                    if im is not None:
                        rostros.append(self._normalizar_rostro(im))
                        ids.append(id_actual)
                id_actual += 1

        if not rostros or not hasattr(cv2, "face"):
            for r in (ruta_yml, ruta_json):
                if os.path.isfile(r):
                    os.remove(r)
            self.reconocedor = None
            self.etiquetas = {}
            return 0

        rec = cv2.face.LBPHFaceRecognizer_create()
        rec.train(rostros, np.array(ids))
        rec.write(ruta_yml)
        with open(ruta_json, "w", encoding="utf-8") as f:
            json.dump(etiquetas, f, ensure_ascii=False, indent=2)

        self.cargar_modelo_facial()
        return len(etiquetas)

    def detectar(self, img):
        alto, ancho = img.shape[:2]
        gris = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)
        caras = self.face_cascade.detectMultiScale(
            gris, scaleFactor=1.15, minNeighbors=6, minSize=(60, 60)
        )

        resultados = []
        if len(caras) > 0:
            for (x, y, w, h) in caras:
                rostro = self._normalizar_rostro(gris[y : y + h, x : x + w])
                autorizado = False
                nombre = "INTRUSO"
                conf = 0.85

                if self.reconocedor is not None:
                    id_pred, dist = self.reconocedor.predict(rostro)
                    etiqueta = self.etiquetas.get(str(id_pred))
                    if etiqueta and dist <= self.umbral_facial:
                        autorizado = True
                        nombre = f"{etiqueta} ({dist:.1f})"
                    else:
                        nombre = f"INTRUSO ({dist:.1f})"

                resultados.append({
                    "box": (int(x), int(y), int(x + w), int(y + h)),
                    "confianza": conf,
                    "autorizado": autorizado,
                    "nombre": nombre,
                })
            return resultados

        # Respaldo si no hay rostro frontal claro pero si silueta de persona
        if self.modo == "ssd" and self.net is not None:
            blob = cv2.dnn.blobFromImage(
                cv2.resize(img, (300, 300)), 0.007843, (300, 300), 127.5
            )
            self.net.setInput(blob)
            dets = self.net.forward()
            for i in range(dets.shape[2]):
                conf = float(dets[0, 0, i, 2])
                clase = int(dets[0, 0, i, 1])
                if clase == 15 and conf >= self.umbral:
                    box = dets[0, 0, i, 3:7] * np.array([ancho, alto, ancho, alto])
                    x1, y1, x2, y2 = box.astype("int")
                    resultados.append({
                        "box": (max(0, x1), max(0, y1), min(ancho, x2), min(alto, y2)),
                        "confianza": conf,
                        "autorizado": False,
                        "nombre": "INTRUSO",
                    })
        else:
            cuerpos = self.body_cascade.detectMultiScale(gris, 1.1, 3)
            for (x, y, w, h) in cuerpos:
                resultados.append({
                    "box": (int(x), int(y), int(x + w), int(y + h)),
                    "confianza": 0.7,
                    "autorizado": False,
                    "nombre": "INTRUSO",
                })
        return resultados

    def dibujar(self, img, dets, estado_texto=""):
        salida = img.copy()
        for d in dets:
            x1, y1, x2, y2 = d["box"]
            aut = d.get("autorizado", False)
            color = (34, 197, 94) if aut else (0, 0, 255)
            etiqueta = d.get("nombre", "AUTORIZADO" if aut else "INTRUSO")
            cv2.rectangle(salida, (x1, y1), (x2, y2), color, 2)
            cv2.putText(
                salida, etiqueta, (x1, max(18, y1 - 8)),
                cv2.FONT_HERSHEY_SIMPLEX, 0.55, color, 2
            )
        if estado_texto:
            cv2.putText(
                salida, f"AuraGuard: {estado_texto}", (8, 20),
                cv2.FONT_HERSHEY_SIMPLEX, 0.52, (56, 189, 248), 2
            )
        return salida