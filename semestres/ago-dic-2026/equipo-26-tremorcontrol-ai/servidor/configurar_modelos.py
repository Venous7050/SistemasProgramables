# Proyecto: Cuchara estabilizadora | Equipo 26
# Integrantes: Jorge Juan Antonio Flores Rodríguez (23241113); Brandon Imanol Ramírez López (23241111)
# Objetivo: Descargar modelos oficiales de detección y reconocimiento.

# Proyecto: Cuchara estabilizadora | Equipo 26 | Sistemas Programables
# Objetivo: descargar los modelos oficiales de deteccion y reconocimiento.
from pathlib import Path
from urllib.request import urlretrieve

base = Path(__file__).resolve().parent / "modelos"
base.mkdir(exist_ok=True)
root = "https://media.githubusercontent.com/media/opencv/opencv_zoo/main/models/"
files = [
    ("face_detection_yunet", "face_detection_yunet_2023mar.onnx", 200000),
    ("face_recognition_sface", "face_recognition_sface_2021dec.onnx", 30000000),
]
for folder, name, minimum in files:
    path = base / name
    if not path.exists() or path.stat().st_size < minimum:
        print("Descargando", name)
        tmp = path.with_suffix(".tmp")
        urlretrieve(root + folder + "/" + name, tmp)
        if tmp.stat().st_size < minimum:
            raise RuntimeError("Descarga incompleta: " + name)
        tmp.replace(path)
    print("Listo:", path.name)

