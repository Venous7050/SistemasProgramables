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
# Archivo: servidor/nautilus_server/application/adapters/vision/detection.py

"""Lógica pura de detecciones y estados; no acciona actuadores."""
from dataclasses import dataclass


@dataclass(frozen=True)
class Mancha:
    confianza: float
    x1: int
    y1: int
    x2: int
    y2: int
    posicion: str


def clasificar_posicion(x1, x2, ancho):
    """Posición horizontal relativa del centro de la caja."""
    if ancho <= 0:
        raise ValueError("El ancho debe ser positivo")
    centro = ((x1 + x2) / 2) / ancho
    if centro < 1 / 3:
        return "izquierda"
    if centro > 2 / 3:
        return "derecha"
    return "centro"


class FiltroTemporal:
    """Confirma cambios después de N fotogramas consecutivos."""
    def __init__(self, necesarios=3):
        if necesarios < 1:
            raise ValueError("necesarios debe ser >= 1")
        self.necesarios = necesarios
        self.estado = None
        self.candidato = None
        self.consecutivos = 0

    def actualizar(self, hay_mancha):
        objetivo = bool(hay_mancha)
        if objetivo == self.estado:
            self.candidato = None
            self.consecutivos = 0
            return None
        if self.candidato != objetivo:
            self.candidato = objetivo
            self.consecutivos = 1
        else:
            self.consecutivos += 1
        if self.consecutivos >= self.necesarios:
            self.estado = objetivo
            self.candidato = None
            self.consecutivos = 0
            return objetivo
        return None
