# NAUTILUS-V6 | ENCABEZADO ACADEMICO
# Institucion: Tecnologico Nacional de Mexico, Campus Leon
# Materia: Sistemas Programables
# Periodo: Agosto - Diciembre 2026
# Proyecto: NAUTILUS-V6
# Equipo: 11
# Integrantes:
#   Gonzalez Valderrama Carla Navil
#   Torres Juarez Fabian
#   Campos Govea Johan Yohed
# Archivo: servidor/nautilus_server/application/adapters/vision/yolo_detector.py

"""Adaptador Ultralytics: carga modelo una vez, devuelve cajas de 'aceite'."""
from .detection import Mancha, clasificar_posicion


class DetectorAceite:
    def __init__(self, modelo, confianza=0.45, device=None):
        if not 0 < confianza <= 1:
            raise ValueError("confianza debe estar entre 0 y 1")
        from ultralytics import YOLO
        self.modelo = YOLO(str(modelo))
        self.confianza = confianza
        self.device = device

    def detectar(self, frame):
        alto, ancho = frame.shape[:2]
        argumentos = {"source": frame, "conf": self.confianza, "verbose": False, "imgsz": 640}
        if self.device is not None:
            argumentos["device"] = self.device
        resultado = self.modelo.predict(**argumentos)[0]
        manchas = []
        if resultado.boxes is None:
            return manchas
        for caja in resultado.boxes:
            clase = int(caja.cls[0].item())
            if resultado.names.get(clase) != "aceite":
                continue
            x1, y1, x2, y2 = (int(round(v)) for v in caja.xyxy[0].tolist())
            confianza = float(caja.conf[0].item())
            manchas.append(Mancha(confianza, x1, y1, x2, y2,
                                   clasificar_posicion(x1, x2, ancho)))
        return sorted(manchas, key=lambda mancha: mancha.confianza, reverse=True)
