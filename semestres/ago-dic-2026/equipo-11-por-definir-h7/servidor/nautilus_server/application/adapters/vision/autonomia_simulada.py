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
# Archivo: servidor/nautilus_server/application/adapters/vision/autonomia_simulada.py

"""Planificador simulado. No publica MQTT, no acciona motores ni bombas.

La cámara monocular no permite inferir distancia física al aceite sin calibración.
La recolección solo se representa si un sensor de proximidad SIMULADO lo autoriza.
"""
from dataclasses import dataclass, asdict


@dataclass(frozen=True)
class DecisionSimulada:
    estado: str
    accion: str
    objetivo_x: float | None
    objetivo_y: float | None
    confianza: float | None
    motivo: str
    simulacion: bool = True
    actuadores_reales: bool = False

    def json(self):
        return asdict(self)


class AutonomiaSimulada:
    def __init__(self, confirmaciones=3, perdida=4, banda_central=0.12):
        if confirmaciones < 1 or perdida < 1 or not 0 < banda_central < 0.5:
            raise ValueError('Parámetros de simulación no válidos')
        self.confirmaciones = confirmaciones
        self.perdida = perdida
        self.banda_central = banda_central
        self.visibles = 0
        self.ausentes = 0
        self.estado = 'BUSCANDO'

    def actualizar(self, manchas, ancho, alto, *, obstaculos_libres=False,
                   enlace_ok=True, control_manual=False, proximidad_simulada=False):
        if ancho <= 0 or alto <= 0:
            raise ValueError('Dimensiones de fotograma no válidas')
        # Escoger una sola mancha consistente, inicialmente por confianza.
        objetivo = max(manchas, key=lambda m: m.confianza) if manchas else None
        if objetivo:
            self.visibles += 1
            self.ausentes = 0
        else:
            self.ausentes += 1
            self.visibles = 0
        x = ((objetivo.x1 + objetivo.x2) / (2 * ancho)) if objetivo else None
        y = ((objetivo.y1 + objetivo.y2) / (2 * alto)) if objetivo else None
        conf = round(float(objetivo.confianza), 4) if objetivo else None
        def decision(estado, accion, motivo):
            self.estado = estado
            return DecisionSimulada(estado, accion, round(x, 4) if x is not None else None,
                                     round(y, 4) if y is not None else None, conf, motivo)
        # Las barreras se evalúan antes de toda intención de movimiento.
        if control_manual:
            return decision('BLOQUEADO', 'DETENER', 'Control manual prioritario')
        if not enlace_ok:
            return decision('BLOQUEADO', 'DETENER', 'Enlace no verificado')
        if not obstaculos_libres:
            return decision('BLOQUEADO', 'DETENER', 'Obstáculos no verificados: no se autoriza avanzar')
        if objetivo is None:
            if self.ausentes < self.perdida and self.estado not in ('BUSCANDO', 'BLOQUEADO'):
                return decision('VERIFICANDO', 'DETENER', 'Objetivo temporalmente perdido')
            return decision('BUSCANDO', 'BUSCAR', 'No hay objetivo confirmado; intención simulada de búsqueda')
        if self.visibles < self.confirmaciones:
            return decision('DETECTANDO', 'DETENER', 'Confirmando objetivo entre fotogramas')
        if x < 0.5 - self.banda_central:
            return decision('ALINEANDO', 'GIRAR_IZQUIERDA', 'Objetivo a la izquierda de la imagen')
        if x > 0.5 + self.banda_central:
            return decision('ALINEANDO', 'GIRAR_DERECHA', 'Objetivo a la derecha de la imagen')
        if proximidad_simulada:
            return decision('RECOLECTANDO', 'RECOLECTAR_SIMULADO',
                            'Proximidad marcada manualmente como simulada; no se activa bomba real')
        return decision('APROXIMANDO', 'AVANZAR_SIMULADO',
                        'Objetivo centrado; distancia real desconocida, solo intención de aproximación')
