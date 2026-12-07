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
# Archivo: servidor/nautilus_server/application/adapters/vision/mqtt_simulado.py

"""MQTT exclusivamente SIMULADO; nunca usar tópicos nautilus/v1/.../command.

No controla GPIO, PWM ni hardware. Separa intentos de actuaciones virtuales.
"""
from __future__ import annotations

import json
import time
from dataclasses import dataclass, asdict

TOPIC_BASE = 'nautilus/simulacion/v1/nautilus-01'
TOPIC_INTENCION = TOPIC_BASE + '/intencion'
TOPIC_ESTADO = TOPIC_BASE + '/estado_actuadores'
ACCIONES = {'DETENER', 'BUSCAR', 'GIRAR_IZQUIERDA', 'GIRAR_DERECHA',
            'AVANZAR_SIMULADO', 'RECOLECTAR_SIMULADO'}


@dataclass(frozen=True)
class ActuadoresVirtuales:
    motor_izquierdo: int = 0  # porcentaje abstracto 0..100; no PWM real
    motor_derecho: int = 0
    servo_abierto: bool = False
    bomba_encendida: bool = False
    accion: str = 'DETENER'
    simulacion: bool = True
    hardware: bool = False

    def json(self):
        return asdict(self)


def traducir_accion(accion: str) -> ActuadoresVirtuales:
    """Traductor deliberadamente NO conectado a firmware real."""
    if accion not in ACCIONES:
        return ActuadoresVirtuales()
    if accion == 'GIRAR_IZQUIERDA':
        return ActuadoresVirtuales(15, 35, accion=accion)
    if accion == 'GIRAR_DERECHA':
        return ActuadoresVirtuales(35, 15, accion=accion)
    if accion == 'AVANZAR_SIMULADO':
        return ActuadoresVirtuales(30, 30, accion=accion)
    if accion == 'RECOLECTAR_SIMULADO':
        return ActuadoresVirtuales(0, 0, servo_abierto=True, bomba_encendida=True, accion=accion)
    return ActuadoresVirtuales(accion=accion)


def validar_intencion(data, now_ms=None):
    """Valida payload de simulación; caduca y falla seguro."""
    if not isinstance(data, dict) or data.get('simulacion') is not True or data.get('hardware') is not False:
        raise ValueError('Mensaje no es de simulación')
    if data.get('accion') not in ACCIONES:
        raise ValueError('Acción inválida')
    if type(data.get('seq')) is not int or data['seq'] < 1:
        raise ValueError('Secuencia inválida')
    if type(data.get('timestamp_ms')) is not int:
        raise ValueError('Tiempo inválido')
    if type(data.get('ttl_ms')) is not int or not 100 <= data['ttl_ms'] <= 2000:
        raise ValueError('TTL inválido')
    now_ms = int(time.time() * 1000) if now_ms is None else int(now_ms)
    if data['timestamp_ms'] > now_ms + 2000 or now_ms > data['timestamp_ms'] + data['ttl_ms']:
        raise ValueError('Mensaje fuera de ventana temporal')
    return data['accion']


def paquete_intencion(accion, seq, ttl_ms=1200):
    if accion not in ACCIONES:
        accion = 'DETENER'
    return {'schema': 1, 'simulacion': True, 'hardware': False, 'accion': accion,
            'seq': seq, 'timestamp_ms': int(time.time() * 1000), 'ttl_ms': ttl_ms}


def construir_cliente(client_id):
    try:
        import paho.mqtt.client as mqtt
    except ImportError as exc:
        raise RuntimeError('Instala paho-mqtt: python -m pip install paho-mqtt') from exc
    return mqtt.Client(mqtt.CallbackAPIVersion.VERSION2, client_id=client_id)
