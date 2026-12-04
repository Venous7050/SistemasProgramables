# MEOWGUARD — Sistemas Programables
# Integrantes: Mónica Moreno Torres (23241119) y Leonardo Gael Niño Cabrera (23240382)
# Archivo: vision/entrenar.py
# Objetivo: Entrenar YOLO11n, evaluar el conjunto de prueba y exportar el modelo ONNX.

"""Entrena YOLO11n, evalúa en test y exporta el mejor checkpoint a ONNX."""

import argparse
import json
from pathlib import Path

from preparar import CLASSES, ROOT


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--data", type=Path, default=ROOT / "data/meowguard/dataset.yaml")
    parser.add_argument("--weights", default="yolo11n.pt")
    parser.add_argument("--resume", type=Path)
    parser.add_argument("--name", default="meowguard")
    parser.add_argument("--device", default="cpu")
    parser.add_argument("--epochs", type=int, default=40)
    parser.add_argument("--size", type=int, default=416)
    parser.add_argument("--batch", type=int, default=8)
    parser.add_argument("--threads", type=int, default=6)
    parser.add_argument("--minimum", type=int, default=3000)
    args = parser.parse_args()
    data = args.data.resolve()
    counts = json.loads(data.with_name("resumen.json").read_text(encoding="utf-8"))
    if any(counts["train"]["classes"][name] < args.minimum for name in CLASSES):
        parser.error(f"Se necesitan al menos {args.minimum} imágenes de entrenamiento por clase")

    import torch
    from ultralytics import YOLO

    torch.set_num_threads(args.threads)
    if args.resume:
        model = YOLO(str(args.resume.resolve()))
        model.train(resume=True, device=args.device)
    else:
        local_weights = ROOT / "cache" / args.weights
        model = YOLO(str(local_weights) if local_weights.is_file() else args.weights)
        model.train(
            data=str(data), epochs=args.epochs, imgsz=args.size, batch=args.batch,
            device=args.device, workers=0, seed=42, project=str(ROOT / "runs"),
            name=args.name, patience=12, close_mosaic=min(5, args.epochs // 3),
            fliplr=0.5, translate=0.08, scale=0.35,
        )

    trainer = model.trainer
    trained = YOLO(str(trainer.best))
    image_size = trainer.args.imgsz
    metrics = trained.val(
        data=str(data), split="test", imgsz=image_size, batch=args.batch,
        device=args.device, workers=0, plots=True, project=str(trainer.save_dir), name="test",
    )
    per_class = {
        CLASSES[int(class_id)]: dict(zip(("precision", "recall", "mAP50", "mAP50-95"),
                                       map(float, metrics.box.class_result(index))))
        for index, class_id in enumerate(metrics.box.ap_class_index)
    }
    report = {"mAP50": float(metrics.box.map50), "mAP50-95": float(metrics.box.map),
              "test": counts["test"], "classes": per_class}
    report_path = trainer.save_dir / "metricas_test.json"
    report_path.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    print(f"Métricas: {report_path}", flush=True)

    export = trained.export(format="onnx", imgsz=image_size, opset=17, simplify=False, device="cpu")
    import onnx

    onnx.checker.check_model(export)
    print(f"Modelo ONNX verificado: {export}", flush=True)


if __name__ == "__main__":
    main()
