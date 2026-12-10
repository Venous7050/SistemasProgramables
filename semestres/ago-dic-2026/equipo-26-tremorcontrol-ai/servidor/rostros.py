# Proyecto: Cuchara estabilizadora | Equipo 26
# Integrantes: Jorge Juan Antonio Flores Rodríguez (23241113); Brandon Imanol Ramírez López (23241111)
# Objetivo: Vista previa, detección YuNet y reconocimiento SFace.

import base64
import json
import threading
import time
import uuid

from pathlib import Path


class Rostros:

    def __init__(self, base, camera, threshold, snapshot=None):

        self.base = Path(base)

        self.data = self.base / "privado" / "rostros"

        self.data.mkdir(parents=True, exist_ok=True)

        self.camera = camera
        self.snapshot = snapshot
        self.threshold = threshold

        self.lock = threading.Lock()

        self.frames = {}

        self.detector = None
        self.recognizer = None

    def _models(self):

        import cv2
        import numpy as np

        modelos = self.base / "modelos"

        if self.detector is None:

            self.detector = cv2.FaceDetectorYN.create(
                str(modelos / "face_detection_yunet_2023mar.onnx"),
                "",
                (320, 320),
                0.9,
                0.3,
                5000
            )

        return cv2, np

    def _image(self):

        cv2, np = self._models()

        if self.camera != "esp32_cam":

            raise RuntimeError(
                "Configura camera como esp32_cam"
            )

        raw = self.snapshot()

        img = cv2.imdecode(
            np.frombuffer(raw, dtype=np.uint8),
            cv2.IMREAD_COLOR
        )

        if img is None:

            raise RuntimeError("JPEG invalido")

        return img

    def _detect(self, img):

        self._models()

        h, w = img.shape[:2]

        self.detector.setInputSize((w, h))

        _, faces = self.detector.detect(img)

        return [] if faces is None else list(faces)

    def _prune(self):

        now = time.monotonic()

        self.frames = {
            k: v for k, v in self.frames.items()
            if now - v[0] < 90
        }

        while len(self.frames) > 4:

            del self.frames[next(iter(self.frames))]

    def clear_preview(self):

        with self.lock:

            self.frames.clear()

    def preview(self):

        with self.lock:

            cv2, np = self._models()

            img = self._image()

            faces = self._detect(img)

            valid = (
                len(faces) == 1
                and min(faces[0][2], faces[0][3]) >= 60
            )

            marked = img.copy()

            for face in faces:

                x, y, w, h = map(int, face[:4])

                color = (
                    (65, 220, 90)
                    if valid
                    else (0, 180, 255)
                )

                cv2.rectangle(
                    marked,
                    (x, y),
                    (x+w, y+h),
                    color,
                    2
                )

                for i in range(4, 14, 2):

                    cv2.circle(
                        marked,
                        (int(face[i]), int(face[i+1])),
                        2,
                        color,
                        -1
                    )

            ok, jpeg = cv2.imencode(
                ".jpg",
                marked,
                [cv2.IMWRITE_JPEG_QUALITY, 85]
            )

            if not ok:

                raise RuntimeError(
                    "No se pudo generar la vista previa"
                )

            frame_id = uuid.uuid4().hex

            self.frames[frame_id] = (
                time.monotonic(),
                img
            )

            self._prune()

            if valid:

                msg = "Rostro detectado correctamente"

            elif not faces:

                msg = "No se detecta un rostro"

            elif len(faces) > 1:

                msg = "Debe aparecer una sola persona"

            else:

                msg = "Acerca el rostro a la camara"

            return {
                "frame_id": frame_id,
                "rostro_detectado": bool(valid),
                "cantidad": len(faces),
                "imagen": (
                    "data:image/jpeg;base64,"
                    + base64.b64encode(
                        jpeg.tobytes()
                    ).decode("ascii")
                ),
                "mensaje": msg
            }

    def _feature(self, frame_id=None, require_frame=False):

        cv2, np = self._models()

        if frame_id:

            self._prune()

            item = self.frames.pop(frame_id, None)

            if item is None:

                raise ValueError("La captura caduco")

            img = item[1]

        elif require_frame:

            raise ValueError("Abre la camara primero")

        else:

            img = self._image()

        self.frames.clear()

        faces = self._detect(img)

        if len(faces) != 1:

            raise ValueError(
                "Debe aparecer exactamente un rostro"
            )

        face = faces[0]

        if min(face[2], face[3]) < 60:

            raise ValueError(
                "Acerca el rostro a la camara"
            )

        if self.recognizer is None:

            self.recognizer = cv2.FaceRecognizerSF.create(
                str(
                    self.base / "modelos" /
                    "face_recognition_sface_2021dec.onnx"
                ),
                ""
            )

        aligned = self.recognizer.alignCrop(img, face)

        vec = self.recognizer.feature(aligned).reshape(-1)

        norm = float(np.linalg.norm(vec))

        if not np.isfinite(norm) or norm < 1e-9:

            raise ValueError("Vector facial invalido")

        vec = vec / norm

        x, y, w, h = map(int, face[:4])

        pad = int(max(w, h) * 0.20)

        cropped = img[
            max(0, y-pad):min(img.shape[0], y+h+pad),
            max(0, x-pad):min(img.shape[1], x+w+pad)
        ]

        if cropped.size == 0:

            raise ValueError("Recorte facial invalido")

        return cv2, np, cropped, vec

    def registrar(self, nombre, frame_id=None):

        if not nombre.strip() or len(nombre) > 60:

            raise ValueError("Escribe un nombre valido")

        with self.lock:

            cv2, np, img, vec = self._feature(
                frame_id,
                require_frame=True
            )

            uid = uuid.uuid4().hex

            folder = self.data / uid

            folder.mkdir()

            if not cv2.imwrite(
                str(folder / "rostro.jpg"),
                img
            ):

                raise RuntimeError("Error al guardar foto")

            np.save(
                folder / "vector.npy",
                vec,
                allow_pickle=False
            )

            perfil = {
                "id": uid,
                "nombre": nombre.strip()
            }

            (folder / "perfil.json").write_text(
                json.dumps(perfil, ensure_ascii=False),
                encoding="utf-8"
            )

            print("ROSTRO REGISTRADO:", nombre)

            return uid

    def reconocer(self, guardar=False, frame_id=None):

        with self.lock:

            cv2, np, img, vec = self._feature(frame_id)

            best = (-1.0, None)

            for profile in self.data.glob("*/perfil.json"):

                try:

                    info = json.loads(
                        profile.read_text(encoding="utf-8")
                    )

                    saved = np.load(
                        profile.parent / "vector.npy",
                        allow_pickle=False
                    )

                    score = float(np.dot(saved, vec))

                    if score > best[0]:

                        best = (score, info)

                except (OSError, ValueError, KeyError):

                    continue

            if best[1] is None or best[0] < self.threshold:

                print("ACCESO DENEGADO")

                return {
                    "match": False,
                    "score": round(best[0], 3)
                }

            result = {
                "match": True,
                "id": best[1]["id"],
                "nombre": best[1]["nombre"],
                "score": round(best[0], 3)
            }

            if guardar:

                idfoto = uuid.uuid4().hex

                folder = self.base / "privado" / "capturas"

                folder.mkdir(exist_ok=True)

                if not cv2.imwrite(
                    str(folder / (idfoto + ".jpg")),
                    img
                ):

                    raise RuntimeError(
                        "No se pudo guardar captura"
                    )

                result["foto_id"] = idfoto

            print("ROSTRO RECONOCIDO:", result["nombre"])

            return result


