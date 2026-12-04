# MEOWGUARD — Sistemas Programables
# Integrantes: Mónica Moreno Torres (23241119) y Leonardo Gael Niño Cabrera (23240382)
# Archivo: vision/detectar.py
# Objetivo: Obtener imágenes y emitir detecciones con cajas, confianza y vista previa opcional.

"""Detecta objetos en fotos, en la webcam o en capturas JPEG de la ESP32-CAM."""

import argparse
import json
import sys
import time
from datetime import datetime, timezone
from pathlib import Path

import cv2
import numpy as np
import requests
import torch
from ultralytics import YOLO

from preparar import CLASSES, ROOT

ROACH_WEIGHTS = ROOT / "runs/cucarachas/roachblocker.onnx"
ROACH_CLASS = CLASSES.index("cucaracha")


def capture(session, url):
    limit = 2 * 1024 * 1024
    with session.get(url, timeout=(3, 5), stream=True) as response:
        response.raise_for_status()
        data = bytearray()
        for chunk in response.iter_content(32768):
            data.extend(chunk)
            if len(data) > limit:
                raise ValueError("La captura excede 2 MiB")
    image = cv2.imdecode(np.frombuffer(data, dtype=np.uint8), cv2.IMREAD_COLOR)
    if image is None:
        raise ValueError("La cámara no devolvió un JPEG válido")
    return image


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    source = parser.add_mutually_exclusive_group(required=True)
    source.add_argument("--camera", help="URL de captura JPEG, p. ej. http://192.168.1.50/capture")
    source.add_argument("--webcam", nargs="?", const=0, type=int, help="Índice de la webcam local (0 por defecto)")
    source.add_argument("--image", type=Path)
    parser.add_argument("--model", type=Path, default=ROOT / "runs/meowguard/weights/best.pt")
    parser.add_argument("--size", type=int, help="Tamaño de inferencia. Para ONNX fijo debe coincidir con la exportación.")
    parser.add_argument("--confidence", type=float, default=0.25)
    parser.add_argument("--refuerzo-cucarachas", action="store_true",
                        help="Usa Roach Blocker para detectar cucarachas")
    parser.add_argument("--interval", type=float, default=0.4)
    parser.add_argument("--preview", action="store_true")
    parser.add_argument("--once", action="store_true")
    args = parser.parse_args()
    if not 0 <= args.confidence <= 1 or args.interval < 0:
        parser.error("Revisa la confianza y el intervalo")
    if args.webcam is not None and args.webcam < 0:
        parser.error("El índice de la webcam debe ser 0 o mayor")
    if not args.model.is_file():
        parser.error(f"No existe el modelo: {args.model}")
    if args.refuerzo_cucarachas and not ROACH_WEIGHTS.is_file():
        parser.error(f"Falta el modelo de refuerzo: {ROACH_WEIGHTS}")
    if args.image and not args.image.is_file():
        parser.error(f"No existe la imagen: {args.image}")
    if args.model.suffix.lower() == ".onnx" and args.size is None:
        import onnx

        shape = onnx.load(str(args.model)).graph.input[0].type.tensor_type.shape
        args.size = [dimension.dim_value for dimension in shape.dim[-2:]]
        if not all(args.size):
            parser.error("Indica --size para un ONNX de tamaño dinámico")

    model = YOLO(str(args.model), task="detect")
    if tuple(model.names[index] for index in sorted(model.names)) != CLASSES:
        parser.error("Se requiere un modelo entrenado con las cuatro clases de MEOWGUARD")
    roach_model = YOLO(str(ROACH_WEIGHTS), task="detect") if args.refuerzo_cucarachas else None
    prediction = {"imgsz": args.size} if args.size else {}
    webcam = None
    try:
        if args.webcam is not None:
            webcam = cv2.VideoCapture(args.webcam)
            if not webcam.isOpened():
                print(f"No se pudo abrir la webcam {args.webcam}. Revisa el acceso a la cámara, "
                      "cierra otras apps que la usen o prueba otro índice.", file=sys.stderr)
                return 1
        with requests.Session() as session:
            while True:
                started = time.monotonic()
                try:
                    if webcam is not None:
                        ok, image = webcam.read()
                        if not ok or image is None:
                            raise ValueError("La webcam no entregó un fotograma")
                    else:
                        image = capture(session, args.camera) if args.camera else str(args.image)
                except (requests.RequestException, ValueError) as error:
                    print(f"Cámara: {error}", file=sys.stderr, flush=True)
                    if args.once or webcam is not None:
                        return 1
                    time.sleep(max(1, args.interval))
                    continue
                result = model.predict(image, conf=args.confidence, device="cpu", rect=False,
                                       verbose=False, **prediction)[0]
                if roach_model is not None:
                    roaches = roach_model.predict(image, conf=0.30, imgsz=512, device="cpu",
                                                 rect=False, verbose=False)[0].boxes.data.clone()
                    roaches[:, -1] = ROACH_CLASS
                    other_boxes = result.boxes.data[result.boxes.cls != ROACH_CLASS]
                    result.update(boxes=torch.cat((other_boxes, roaches)))
                objects = [
                    {"clase": CLASSES[int(class_id)], "confianza": round(score, 4),
                     "xyxy": [round(value, 1) for value in coords]}
                    for class_id, score, coords in zip(result.boxes.cls.tolist(),
                                                       result.boxes.conf.tolist(),
                                                       result.boxes.xyxy.tolist())
                ]
                print(json.dumps({"utc": datetime.now(timezone.utc).isoformat(),
                                  "detecciones": objects}, ensure_ascii=False), flush=True)
                if args.preview:
                    cv2.imshow("MEOWGUARD", result.plot())
                    if cv2.waitKey(0 if args.image else 1) & 0xFF in (27, ord("q")):
                        break
                if args.image or args.once:
                    break
                time.sleep(max(0, args.interval - (time.monotonic() - started)))
    except KeyboardInterrupt:
        pass
    finally:
        if webcam is not None:
            webcam.release()
        if args.preview:
            cv2.destroyAllWindows()
    return 0


if __name__ == "__main__":
    sys.exit(main())
