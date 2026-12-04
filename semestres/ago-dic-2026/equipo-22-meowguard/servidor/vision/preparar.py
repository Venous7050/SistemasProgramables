# MEOWGUARD — Sistemas Programables
# Integrantes: Mónica Moreno Torres (23241119) y Leonardo Gael Niño Cabrera (23240382)
# Archivo: vision/preparar.py
# Objetivo: Descargar, separar, anotar y registrar imágenes de entrenamiento, validación y prueba.

"""Descarga imágenes anotadas y las convierte al formato de detección de YOLO."""

import argparse
import hashlib
import io
import json
import random
import shutil
import threading
import time
from collections import Counter, defaultdict, deque
from concurrent.futures import ThreadPoolExecutor, as_completed
from dataclasses import dataclass
from pathlib import Path
from uuid import uuid4

import requests
from PIL import Image

ROOT = Path(__file__).resolve().parent
CACHE = ROOT / "cache"
CLASSES = ("rata", "cucaracha", "estanteria", "humano")
SPLITS = ("train", "val", "test")
PESTS = (
    "https://huggingface.co/datasets/adR6x/pest_detection_dataset/"
    "resolve/50011917a93cb5d6f529a00c109d56a3c6d6d38d"
)
OI = {
    "train": "https://storage.googleapis.com/openimages/v6/oidv6-train-annotations-bbox.csv",
    "val": "https://storage.googleapis.com/openimages/v5/validation-annotations-bbox.csv",
    "test": "https://storage.googleapis.com/openimages/v5/test-annotations-bbox.csv",
}
OI_CLASSES = {"/m/03__z0": 2, "/m/0gjbg72": 2, "/m/01g317": 3}
OI_VISUAL = "https://storage.googleapis.com/openimages/web_v6/visualizer/annotations_detection_train"
SESSION = threading.local()


@dataclass
class Sample:
    name: str
    url: str
    group: str
    boxes: list
    source: str
    scene: str | None = None

    @property
    def classes(self):
        return {box[0] for box in self.boxes}


def get(url, **kwargs):
    if not hasattr(SESSION, "client"):
        SESSION.client = requests.Session()
    for attempt in range(3):
        try:
            with SESSION.client.get(url, timeout=(12, 45), **kwargs) as response:
                response.raise_for_status()
                return response.content
        except requests.RequestException as exc:
            if attempt == 2 or getattr(exc.response, "status_code", None) == 404:
                raise
            time.sleep(1 + attempt)


def cached(path, url, **kwargs):
    if not path.exists():
        payload = get(url, **kwargs)
        temporary = path.with_suffix(f".{uuid4().hex}.part")
        temporary.write_bytes(payload)
        temporary.replace(path)
    return path


def box(class_id, left, top, right, bottom):
    left, top = max(0.0, left), max(0.0, top)
    right, bottom = min(1.0, right), min(1.0, bottom)
    if right > left and bottom > top:
        return class_id, (left + right) / 2, (top + bottom) / 2, right - left, bottom - top


def pest_samples(split):
    path = cached(CACHE / f"pests-{split}.json", f"{PESTS}/annotations/{split}.json")
    coco = json.loads(path.read_bytes())
    images = {image["id"]: image for image in coco["images"]}
    classes = {category["id"]: {"rat": 0, "cockroach": 1}.get(category["name"])
               for category in coco["categories"]}
    boxes = defaultdict(list)
    for annotation in coco["annotations"]:
        class_id = classes[annotation["category_id"]]
        if class_id is None or annotation.get("iscrowd"):
            continue
        image = images[annotation["image_id"]]
        width, height = image["width"], image["height"]
        x, y, w, h = annotation["bbox"]
        label = box(class_id, x / width, y / height, (x + w) / width, (y + h) / height)
        if label:
            boxes[image["id"]].append(label)
    for image_id, image in images.items():
        job, frame = image["file_name"].split("/")
        yield Sample(f"pest_{job}_{Path(frame).stem}", f"{PESTS}/images/{split}/{job}/{frame}",
                     job, boxes[image_id], "pest-sintetico")


def pest_partitions():
    path = cached(CACHE / "pest-metadata.json", f"{PESTS}/generated_state.json")
    jobs = {job["job_id"]: job["kitchen_id"]
            for job in json.loads(path.read_bytes())["generated_videos"]}
    scenes = sorted(set(jobs.values()))
    random.Random(42).shuffle(scenes)
    holdout = len(scenes) // 10
    split_by_scene = {
        scene: "test" if index < holdout else "val" if index < 2 * holdout else "train"
        for index, scene in enumerate(scenes)
    }
    partitions = {split: [] for split in SPLITS}
    for original_split in SPLITS:
        for sample in pest_samples(original_split):
            sample.scene = jobs[sample.group]
            partitions[split_by_scene[sample.scene]].append(sample)
    return partitions


def oi_rows(payload, partial=False):
    lines = payload.splitlines()
    if partial:
        # Descarta los grupos que puedan quedar cortados en los extremos del rango.
        lines = lines[1:-1]
        if not lines:
            return
        boundary = {lines[0].split(b",", 1)[0], lines[-1].split(b",", 1)[0]}
    else:
        lines = lines[1:]
        boundary = set()
    for line in lines:
        if not any(class_id in line for class_id in (b"/m/01g317,", b"/m/03__z0,", b"/m/0gjbg72,")):
            continue
        fields = line.decode("ascii").split(",")
        if line.split(b",", 1)[0] not in boundary:
            yield fields


def add_oi_boxes(by_id, rows):
    for image_id, _, category, _, x1, x2, y1, y2, _, _, group, depiction, *_ in rows:
        class_id = OI_CLASSES.get(category)
        if class_id is None or group == "1" or depiction == "1":
            continue
        label = box(class_id, float(x1), float(y1), float(x2), float(y2))
        if label:
            by_id[image_id].add(label)


def visual_oi_index(by_id):
    for category in ("/m/03__z0", "/m/0gjbg72"):
        code = category.rsplit("/", 1)[-1]
        try:
            path = cached(CACHE / f"oi-visual-{code}.json", f"{OI_VISUAL}/_m_{code}.json")
            images = json.loads(path.read_bytes())
        except (requests.RequestException, ValueError) as error:
            print(f"Índice por categoría omitido: {error}", flush=True)
            continue
        for image_id, image in images.items():
            labels = set()
            for item in image["objects"]:
                class_id = OI_CLASSES.get(item["category"])
                if class_id is None or {"GroupOf", "Group of", "Depiction"}.intersection(item["attributes"]):
                    continue
                bbox = item["bounding_box"]
                label = box(class_id, *(float(bbox[key]) for key in ("xmin", "ymin", "xmax", "ymax")))
                if label:
                    labels.add(label)
            if any(label[0] == 2 for label in labels):
                by_id.setdefault(image_id, labels)


def train_oi_index(by_id, minimum, workers):
    url = OI["train"]
    size = 8 * 1024 * 1024
    total = 2258447590
    previous_starts = [(total - size) * index // 47 for index in range(48)]
    starts = list(range(0, total - size + 1, size))
    random.Random(42).shuffle(starts)
    starts = [*previous_starts, *starts]
    starts.sort(key=lambda start: not (CACHE / f"oi-range-{start}.csv").is_file())

    def fetch(start):
        end = start + size - 1
        path = cached(CACHE / f"oi-range-{start}.csv", f"{url}?start={start}",
                      headers={"Range": f"bytes={start}-{end}"})
        if path.stat().st_size != size:
            raise ValueError(f"Rango incompleto de Open Images: {start}")
        return list(oi_rows(path.read_bytes(), partial=True))

    visual = {}
    visual_oi_index(visual)
    goal = minimum + max(20, minimum // 12)
    with ThreadPoolExecutor(max_workers=workers) as pool:
        for offset in range(0, len(starts), workers):
            futures = [pool.submit(fetch, start) for start in starts[offset:offset + workers]]
            for future in as_completed(futures):
                try:
                    add_oi_boxes(by_id, future.result())
                except (requests.RequestException, ValueError) as error:
                    print(f"Rango de anotaciones omitido: {error}", flush=True)
            shelves = sum(any(label[0] == 2 for label in labels)
                          for labels in (visual | by_id).values())
            print(f"  índice Open Images: {shelves}/{goal} candidatas con estantería", flush=True)
            if shelves >= goal:
                break
    for image_id, boxes in visual.items():
        by_id.setdefault(image_id, boxes)


def oi_samples(split, minimum, workers, pilot_index=None):
    by_id = defaultdict(set)
    if pilot_index:
        add_oi_boxes(by_id, oi_rows(pilot_index.read_bytes(), partial=True))
    elif split == "train":
        train_oi_index(by_id, minimum, workers)
    else:
        path = cached(CACHE / f"openimages-{split}.csv", OI[split])
        add_oi_boxes(by_id, oi_rows(path.read_bytes()))
    bucket = "train" if pilot_index else "validation" if split == "val" else split
    for image_id, boxes in by_id.items():
        if pilot_index:
            shard = int(image_id[-4:], 16) % 10
            if split != ("train" if shard < 6 else "val" if shard < 8 else "test"):
                continue
        yield Sample(f"oi_{image_id}", f"https://open-images-dataset.s3.amazonaws.com/{bucket}/{image_id}.jpg",
                     image_id, sorted(boxes), "open-images")


def diverse(samples, rng):
    groups = defaultdict(list)
    for sample in samples:
        groups[sample.group].append(sample)
    for group in groups.values():
        rng.shuffle(group)
    order = list(groups.values())
    rng.shuffle(order)
    active = deque(order)
    while active:
        group = active.popleft()
        yield group.pop()
        if group:
            active.append(group)


def download(sample):
    path = CACHE / "jpg" / f"{sample.name}.jpg"
    try:
        if not path.exists():
            content = get(sample.url)
            with Image.open(io.BytesIO(content)) as image:
                image = image.convert("RGB")
                image.thumbnail((960, 960))
                temporary = path.with_suffix(f".{uuid4().hex}.part")
                image.save(temporary, "JPEG", quality=92)
                temporary.replace(path)
        return path, hashlib.sha256(path.read_bytes()).hexdigest()
    except (requests.RequestException, OSError) as error:
        return None, str(error)


def collect(samples, quotas, workers, rng, seen_hashes):
    counts = Counter()
    chosen = set()
    candidates = list(diverse(samples, rng))
    queues = {key: deque(sample for sample in candidates
                         if (key in sample.classes if key >= 0 else not sample.boxes))
              for key in quotas}
    failed_batches = 0
    with ThreadPoolExecutor(max_workers=workers) as pool:
        while any(counts[key] < goal and queues[key] for key, goal in quotas.items()):
            batch = {}
            for key, goal in quotas.items():
                missing = min(workers * 2, goal - counts[key])
                while missing > 0 and queues[key]:
                    sample = queues[key].popleft()
                    if sample.name not in chosen and sample.name not in batch:
                        batch[sample.name] = sample
                        missing -= 1
            chosen.update(batch)
            successful = 0
            for sample, (path, digest) in zip(batch.values(), pool.map(download, batch.values())):
                if path is None:
                    print(f"Descarga omitida: {sample.name} ({digest})", flush=True)
                    continue
                successful += 1
                if digest in seen_hashes:
                    continue
                keys = sample.classes or {-1}
                if not any(counts[key] < quotas.get(key, 0) for key in keys):
                    continue
                seen_hashes.add(digest)
                counts.update(keys)
                yield sample, path, digest
            failed_batches = failed_batches + 1 if batch and successful == 0 else 0
            if failed_batches >= 3:
                print("Tres lotes sin descargas exitosas. Las imágenes válidas quedan en caché.", flush=True)
                raise SystemExit(75)
            print(f"  descargadas: {dict(sorted(counts.items()))}", flush=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, default=ROOT / "data" / "meowguard")
    parser.add_argument("--train", type=int, default=3000, help="Mínimo por clase en entrenamiento")
    parser.add_argument("--val", type=int, default=150)
    parser.add_argument("--test", type=int, default=150)
    parser.add_argument("--workers", type=int, default=24)
    parser.add_argument("--pilot-index", type=Path,
                        help="CSV parcial del train de Open Images para un piloto independiente")
    args = parser.parse_args()
    if min(args.train, args.val, args.test, args.workers) < 1:
        parser.error("Todos los tamaños deben ser positivos")
    output = args.output.resolve()
    if output.exists():
        parser.error(f"La carpeta de salida ya existe: {output}")
    CACHE.mkdir(exist_ok=True)
    (CACHE / "jpg").mkdir(exist_ok=True)
    all_hashes = set()
    pests = pest_partitions()
    staging = output.with_name(f".{output.name}-{uuid4().hex[:8]}.preparando")
    staging.mkdir(parents=True)
    all_groups = set()
    report = {}
    for split in SPLITS:
        minimum = getattr(args, split)
        images = staging / "images" / split
        labels = staging / "labels" / split
        images.mkdir(parents=True)
        labels.mkdir(parents=True)
        counts = Counter()
        image_count = 0
        current_groups = set()
        sources = (
            (pests[split], {0: minimum, 1: minimum, -1: max(1, minimum // 10)}),
            (oi_samples(split, minimum, args.workers, args.pilot_index), {2: minimum, 3: minimum}),
        )
        with (staging / "manifest.jsonl").open("a", encoding="utf-8") as manifest:
            for candidates, quotas in sources:
                print(f"{split}: preparando {', '.join(CLASSES[key] for key in quotas if key >= 0)}", flush=True)
                samples = (sample for sample in candidates if sample.group not in all_groups)
                for sample, path, digest in collect(samples, quotas, args.workers, random.Random(42), all_hashes):
                    destination = images / path.name
                    try:
                        destination.hardlink_to(path)
                    except OSError:
                        shutil.copyfile(path, destination)
                    (labels / f"{sample.name}.txt").write_text(
                        "".join(f"{key} " + " ".join(f"{value:.8f}" for value in coords) + "\n"
                                for key, *coords in sample.boxes), encoding="ascii")
                    current_groups.add(sample.group)
                    image_count += 1
                    counts.update(sample.classes)
                    manifest.write(json.dumps(dict(split=split, image=path.name, source=sample.source,
                                                   group=sample.group, scene=sample.scene,
                                                   url=sample.url, sha256=digest,
                                                   classes=sorted(sample.classes))) + "\n")
        all_groups.update(current_groups)
        report[split] = {"images": image_count, "classes": {name: counts[key] for key, name in enumerate(CLASSES)}}
        print(f"{split}: {report[split]}", flush=True)
        if any(counts[key] < minimum for key in range(len(CLASSES))):
            raise SystemExit(f"{split}: faltan imágenes para alcanzar {minimum} por clase.")
    names = "\n".join(f"  {key}: {name}" for key, name in enumerate(CLASSES))
    (staging / "dataset.yaml").write_text(
        f"path: {json.dumps(output.as_posix(), ensure_ascii=False)}\ntrain: images/train\n"
        f"val: images/val\ntest: images/test\nnames:\n{names}\n", encoding="utf-8")
    (staging / "resumen.json").write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    staging.rename(output)


if __name__ == "__main__":
    try:
        main()
    except requests.RequestException as error:
        print(f"Interrupción de red: {error}", flush=True)
        raise SystemExit(75) from error
