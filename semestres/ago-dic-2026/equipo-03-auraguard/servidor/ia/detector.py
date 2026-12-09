# ============================================
# Proyecto:  AuraGuard - Sistema de Seguridad Transportable
# Archivo:   ia/detector.py
# Objetivo:  Reconocimiento facial rapido (<10 ms) con correlacion centrada (Pearson)
#            en HOG, LBP 4x4, franja periocular (ojos/cejas) y estructura Z-Score.
# Equipo:    Equipo 03 - Andre (23240369), Victor (23240496)
# ============================================

import json
import os
import cv2
import numpy as np


class Detector:
    def __init__(self, dir_modelos, umbral=0.68, umbral_facial=85.0, umbral_hog=0.74):
        self.dir_modelos = dir_modelos
        self.umbral = umbral
        self.umbral_facial = umbral_facial
        self.umbral_hog = umbral_hog

        self.face_cascade = cv2.CascadeClassifier(
            cv2.data.haarcascades + "haarcascade_frontalface_default.xml"
        )
        self.clahe = cv2.createCLAHE(clipLimit=2.0, tileGridSize=(8, 8))
        self.hog = cv2.HOGDescriptor((128, 128), (32, 32), (16, 16), (16, 16), 9)

        # Modo ligero exclusivo Haar + biometria centrada (sin lag en CPU)
        self.net = None
        self.modo = "haar"

        self.reconocedor = None
        self.etiquetas = {}
        self.plantillas = {}
        self.cargar_modelo_facial()

    @staticmethod
    def _centrar_l2(vec):
        """Convierte cualquier vector a media cero y norma 1 (correlacion de Pearson)."""
        v = vec.astype(np.float32) - float(np.mean(vec))
        norma = float(np.linalg.norm(v))
        return v / norma if norma > 1e-6 else v

    def _recortar_zona_facial(self, gris, x, y, w, h):
        """Recorta el nucleo facial (cejas, ojos, nariz, boca) eliminando pelo y fondo."""
        dx = int(w * 0.12)
        dy_sup = int(h * 0.10)
        dy_inf = int(h * 0.08)
        x1 = max(0, x + dx)
        x2 = min(gris.shape[1], x + w - dx)
        y1 = max(0, y + dy_sup)
        y2 = min(gris.shape[0], y + h - dy_inf)
        if (x2 - x1) < 30 or (y2 - y1) < 30:
            return gris[y : y + h, x : x + w]
        return gris[y1:y2, x1:x2]

    def _normalizar_rostro(self, recorte_gris):
        """Redimensiona a 128x128, suaviza ruido JPEG y normaliza iluminacion con CLAHE."""
        res = cv2.resize(recorte_gris, (128, 128))
        suave = cv2.GaussianBlur(res, (3, 3), 0)
        return self.clahe.apply(suave)

    def _vector_hog(self, rostro_128):
        vec = self.hog.compute(rostro_128).flatten().astype(np.float32)
        return self._centrar_l2(vec)

    def _vector_lbp(self, rostro_128):
        """Histograma LBP espacial centrado en cuadricula 4x4."""
        c = rostro_128[1:-1, 1:-1]
        lbp = (
            ((rostro_128[:-2, :-2] >= c).astype(np.uint8) << 7)
            | ((rostro_128[:-2, 1:-1] >= c).astype(np.uint8) << 6)
            | ((rostro_128[:-2, 2:] >= c).astype(np.uint8) << 5)
            | ((rostro_128[1:-1, 2:] >= c).astype(np.uint8) << 4)
            | ((rostro_128[2:, 2:] >= c).astype(np.uint8) << 3)
            | ((rostro_128[2:, 1:-1] >= c).astype(np.uint8) << 2)
            | ((rostro_128[2:, :-2] >= c).astype(np.uint8) << 1)
            | ((rostro_128[1:-1, :-2] >= c).astype(np.uint8))
        )
        hists = []
        paso = lbp.shape[0] // 4
        for i in range(4):
            for j in range(4):
                bloque = lbp[i * paso : (i + 1) * paso, j * paso : (j + 1) * paso]
                h, _ = np.histogram(bloque, bins=32, range=(0, 256))
                hists.append(h.astype(np.float32))
        return self._centrar_l2(np.concatenate(hists))

    def _vector_ojos(self, rostro_128):
        """Firma Z-Score de la franja periocular (cejas, ojos y puente nasal)."""
        franja = rostro_128[14:66, 12:116]
        peq = cv2.resize(franja, (32, 16)).astype(np.float32)
        peq = cv2.GaussianBlur(peq, (3, 3), 0).flatten()
        return self._centrar_l2(peq)

    def _vector_estructura(self, rostro_128):
        """Firma estructural Z-Score 32x32 de luces y sombras del rostro completo."""
        peq = cv2.resize(rostro_128, (32, 32)).astype(np.float32)
        peq = cv2.GaussianBlur(peq, (3, 3), 0).flatten()
        return self._centrar_l2(peq)

    def _generar_variantes(self, rostro_128):
        """Genera variantes de escala y angulo para compensar distancia a la camara."""
        base = cv2.resize(rostro_128, (128, 128))
        variantes = [base, cv2.flip(base, 1)]
        z_in = cv2.resize(base[6:122, 6:122], (128, 128))
        variantes.extend([z_in, cv2.flip(z_in, 1)])
        up = cv2.resize(base[0:120, 4:124], (128, 128))
        down = cv2.resize(base[8:128, 4:124], (128, 128))
        variantes.extend([up, down])
        return variantes

    def cargar_modelo_facial(self):
        ruta_json = os.path.join(self.dir_modelos, "etiquetas_faciales.json")
        ruta_npz = os.path.join(self.dir_modelos, "plantillas_biometricas.npz")
        ruta_yml = os.path.join(self.dir_modelos, "modelo_facial.yml")

        if os.path.isfile(ruta_json) and os.path.isfile(ruta_npz):
            try:
                with open(ruta_json, "r", encoding="utf-8") as f:
                    self.etiquetas = json.load(f)
                plantillas = {}
                requiere_migrar = False
                with np.load(ruta_npz) as data:
                    for idx_str, nombre in self.etiquetas.items():
                        k_hog = f"hog_{idx_str}"
                        k_lbp = f"lbp_{idx_str}"
                        k_ojos = f"ojos_{idx_str}"
                        k_cor = f"cor_{idx_str}"
                        if k_hog in data and k_lbp in data and k_ojos in data and k_cor in data:
                            plantillas[nombre] = {
                                "hog": data[k_hog],
                                "lbp": data[k_lbp],
                                "ojos": data[k_ojos],
                                "cor": data[k_cor],
                            }
                        else:
                            requiere_migrar = True

                if requiere_migrar:
                    dir_aut = os.path.join(os.path.dirname(self.dir_modelos), "autorizados")
                    if os.path.isdir(dir_aut):
                        return self.entrenar_y_recargar(dir_aut) > 0

                self.plantillas = plantillas
                if os.path.isfile(ruta_yml) and hasattr(cv2, "face"):
                    rec = cv2.face.LBPHFaceRecognizer_create()
                    rec.read(ruta_yml)
                    self.reconocedor = rec
                return len(self.plantillas) > 0
            except Exception:
                pass

        self.reconocedor = None
        self.etiquetas = {}
        self.plantillas = {}
        return False

    def extraer_rostro_gray(self, img):
        """Devuelve (rostro_128x128_normalizado, (x, y, w, h)) del rostro mas grande o (None, None)."""
        gris = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)
        caras = self.face_cascade.detectMultiScale(
            gris, scaleFactor=1.18, minNeighbors=5, minSize=(48, 48)
        )
        if len(caras) == 0:
            return None, None
        x, y, w, h = max(caras, key=lambda c: c[2] * c[3])
        zona = self._recortar_zona_facial(gris, int(x), int(y), int(w), int(h))
        recorte = self._normalizar_rostro(zona)
        return recorte, (int(x), int(y), int(w), int(h))

    def entrenar_y_recargar(self, dir_autorizados):
        """Entrena las plantillas centradas desde autorizados/."""
        os.makedirs(self.dir_modelos, exist_ok=True)
        ruta_yml = os.path.join(self.dir_modelos, "modelo_facial.yml")
        ruta_json = os.path.join(self.dir_modelos, "etiquetas_faciales.json")
        ruta_npz = os.path.join(self.dir_modelos, "plantillas_biometricas.npz")

        rostros = []
        ids = []
        etiquetas = {}
        npz_dict = {}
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
                v_hog, v_lbp, v_ojos, v_cor = [], [], [], []

                for arch in archivos:
                    im = cv2.imread(os.path.join(carpeta, arch), cv2.IMREAD_GRAYSCALE)
                    if im is not None:
                        for var in self._generar_variantes(im):
                            rostros.append(var)
                            ids.append(id_actual)
                            v_hog.append(self._vector_hog(var))
                            v_lbp.append(self._vector_lbp(var))
                            v_ojos.append(self._vector_ojos(var))
                            v_cor.append(self._vector_estructura(var))

                if v_hog:
                    npz_dict[f"hog_{id_actual}"] = np.vstack(v_hog)
                    npz_dict[f"lbp_{id_actual}"] = np.vstack(v_lbp)
                    npz_dict[f"ojos_{id_actual}"] = np.vstack(v_ojos)
                    npz_dict[f"cor_{id_actual}"] = np.vstack(v_cor)
                id_actual += 1

        if not rostros:
            for r in (ruta_yml, ruta_json, ruta_npz):
                if os.path.isfile(r):
                    os.remove(r)
            self.reconocedor = None
            self.etiquetas = {}
            self.plantillas = {}
            return 0

        with open(ruta_json, "w", encoding="utf-8") as f:
            json.dump(etiquetas, f, ensure_ascii=False, indent=2)
        np.savez(ruta_npz, **npz_dict)

        if hasattr(cv2, "face"):
            rec = cv2.face.LBPHFaceRecognizer_create()
            rec.train(rostros, np.array(ids))
            rec.write(ruta_yml)

        self.cargar_modelo_facial()
        return len(etiquetas)

    @staticmethod
    def _top_k_media(sims, k=3):
        if len(sims) == 0:
            return 0.0
        k_real = min(k, len(sims))
        return float(np.mean(np.partition(sims, -k_real)[-k_real:]))

    def _evaluar_identidad(self, rostro_128):
        """Evalua correlacion de Pearson (Top-3) separando intrusos (~62%) de autorizados (~88%)."""
        vec_hog = self._vector_hog(rostro_128)
        vec_lbp = self._vector_lbp(rostro_128)
        vec_ojos = self._vector_ojos(rostro_128)
        vec_cor = self._vector_estructura(rostro_128)

        evaluaciones = []
        for nombre, p in self.plantillas.items():
            s_hog = self._top_k_media(p["hog"] @ vec_hog, k=3)
            s_lbp = self._top_k_media(p["lbp"] @ vec_lbp, k=3)
            s_ojos = self._top_k_media(p["ojos"] @ vec_ojos, k=3)
            s_cor = self._top_k_media(p["cor"] @ vec_cor, k=3)
            score = 0.30 * s_hog + 0.25 * s_lbp + 0.25 * s_ojos + 0.20 * s_cor
            evaluaciones.append((score, nombre, s_hog, s_lbp, s_ojos, s_cor))

        if not evaluaciones:
            return False, None, 0.0

        evaluaciones.sort(key=lambda x: x[0], reverse=True)
        mejor_score, mejor_nombre, mejor_hog, mejor_lbp, mejor_ojos, mejor_cor = evaluaciones[0]
        segundo_score = evaluaciones[1][0] if len(evaluaciones) > 1 else 0.0
        margen = mejor_score - segundo_score

        es_valido = (
            mejor_score >= self.umbral_hog
            and mejor_hog >= 0.68
            and mejor_lbp >= 0.68
            and mejor_ojos >= 0.66
            and (len(evaluaciones) == 1 or margen >= 0.04)
        )
        return es_valido, mejor_nombre, max(0.0, mejor_score)

    def detectar(self, img):
        gris = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)
        caras = self.face_cascade.detectMultiScale(
            gris, scaleFactor=1.18, minNeighbors=5, minSize=(48, 48)
        )

        resultados = []
        for (x, y, w, h) in caras:
            zona = self._recortar_zona_facial(gris, int(x), int(y), int(w), int(h))
            rostro = self._normalizar_rostro(zona)
            autorizado = False
            nombre = "INTRUSO"
            etiqueta = None

            if len(self.plantillas) > 0:
                es_valido, cand, score = self._evaluar_identidad(rostro)
                if es_valido:
                    autorizado = True
                    etiqueta = cand
                    nombre = f"{cand} ({score * 100:.0f}%)"
                else:
                    nombre = f"INTRUSO ({score * 100:.0f}%)"

            resultados.append({
                "box": (int(x), int(y), int(x + w), int(y + h)),
                "confianza": 0.90,
                "autorizado": autorizado,
                "nombre": nombre,
                "persona_id": etiqueta,
            })
        return resultados

    def dibujar(self, img, dets, estado_texto=""):
        salida = img.copy()
        alto = salida.shape[0]
        for d in dets:
            x1, y1, x2, y2 = d["box"]
            aut = d.get("autorizado", False)
            color = (34, 197, 94) if aut else (0, 0, 255)
            etiqueta = d.get("nombre", "AUTORIZADO" if aut else "INTRUSO")
            cv2.rectangle(salida, (x1, y1), (x2, y2), color, 2)
            pos_y = y1 - 8 if y1 > 24 else min(alto - 28, y2 + 18)
            cv2.putText(
                salida, etiqueta, (x1, pos_y),
                cv2.FONT_HERSHEY_SIMPLEX, 0.55, color, 2
            )
        if estado_texto:
            cv2.putText(
                salida, f"AuraGuard: {estado_texto}", (8, max(20, alto - 10)),
                cv2.FONT_HERSHEY_SIMPLEX, 0.50, (56, 189, 248), 2
            )
        return salida
