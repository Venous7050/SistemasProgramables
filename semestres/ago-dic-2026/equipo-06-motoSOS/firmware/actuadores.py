# PROYECTO: MotoSOS
# MATERIA: Sistemas Programables
# INTEGRANTES:
# Alan Mauricio Martínez Coronado — 23240005
# Emmanuel Alejandro García Silva — 23240007
# Cristobal Guerrero Fernandez — 23240014
# OBJETIVO: Control seguro de buzzer, ventilador, vibrador y boton cancelar.
from machine import Pin
import config
try:
    import utime as time
except ImportError:
    import time


def _diff(a, b):
    return time.ticks_diff(a, b) if hasattr(time, 'ticks_diff') else a - b


class Actuadores:
    def __init__(self):
        self.buzzer = Pin(config.PIN_BUZZER, Pin.OUT, value=0)
        self.vibrador = Pin(config.PIN_VIBRADOR, Pin.OUT, value=0)
        self.ventilador = Pin(config.PIN_VENTILADOR, Pin.OUT, value=0)
        self.boton = Pin(config.PIN_CANCELAR, Pin.IN, Pin.PULL_UP)
        self.buzzer_manual = False
        self.vibrador_manual = False
        self.ventilador_manual_hasta = None
        self.ultimo_cambio_manual_ms = None
        self.alerta = False

    def boton_presionado(self):
        return self.boton.value() == 0

    def activar_alerta(self):
        self.alerta = True
        self.buzzer.value(1)
        self.vibrador.value(1)

    def detener_alerta(self):
        self.alerta = False
        self.buzzer_manual = False
        self.vibrador_manual = False
        self.buzzer.value(0)
        self.vibrador.value(0)

    def comando(self, topico, valor, ahora=None):
        """Aplica una orden manual individual y devuelve False si la seguridad prevalece."""
        if self.alerta or valor not in (b'ON', b'OFF'):
            return False
        ahora = time.ticks_ms() if ahora is None else ahora
        encender = (valor == b'ON')
        if topico == config.TOP_BUZZER_CMD:
            self.buzzer_manual = encender
            self.buzzer.value(int(encender))
        elif topico == config.TOP_VIBRADOR_CMD:
            self.vibrador_manual = encender
            self.vibrador.value(int(encender))
        elif topico == config.TOP_VENTILADOR_CMD:
            self.ventilador_manual_hasta = (
                time.ticks_add(ahora, config.VENTILADOR_MANUAL_MS)
                if hasattr(time, 'ticks_add') else ahora + config.VENTILADOR_MANUAL_MS)
            self.ventilador.value(int(encender))
        else:
            return False
        self.ultimo_cambio_manual_ms = ahora
        return True

    def bloqueo_impacto_manual(self, ahora=None):
        """Evita que la vibracion mecanica del motor manual dispare un impacto falso en el MPU6050."""
        if self.alerta:
            return False
        if self.vibrador_manual or bool(self.vibrador.value()):
            return True
        if self.ultimo_cambio_manual_ms is not None:
            ahora = time.ticks_ms() if ahora is None else ahora
            ventana = getattr(config, 'INMUNIDAD_COMANDO_MANUAL_MS', 2000)
            if _diff(ahora, self.ultimo_cambio_manual_ms) < ventana:
                return True
        return False

    def ajustar_ventilador(self, temperatura, ahora=None):
        ahora = time.ticks_ms() if ahora is None else ahora
        if (self.ventilador_manual_hasta is not None and
                _diff(ahora, self.ventilador_manual_hasta) >= 0):
            self.ventilador_manual_hasta = None
        if temperatura is not None and self.ventilador_manual_hasta is None:
            self.ventilador.value(int(temperatura > config.UMBRAL_VENTILADOR_C))

    def estado_logico(self, nombre):
        if nombre == 'buzzer':
            return bool(self.buzzer.value())
        if nombre == 'vibrador':
            return bool(self.vibrador.value())
        if nombre == 'ventilador':
            return bool(self.ventilador.value())
        return None

    @property
    def buzzer_activo(self):
        return bool(self.buzzer.value())

    @property
    def vibrador_activo(self):
        return bool(self.vibrador.value())

    @property
    def ventilador_activo(self):
        return bool(self.ventilador.value())

    def modo(self, nombre):
        if nombre == 'ventilador':
            return 'MANUAL_TEMPORAL' if self.ventilador_manual_hasta is not None else 'AUTOMATICO'
        return 'SEGURIDAD' if self.alerta else 'MANUAL'

    def resumen_estados(self):
        resumen = {}
        for nombre in ('buzzer', 'vibrador', 'ventilador'):
            activo = self.estado_logico(nombre)
            resumen[nombre] = {
                'salida_gpio': activo,
                'valor': 'ON' if activo else 'OFF',
                'modo': self.modo(nombre),
            }
        return resumen

    def apagar_todo(self):
        self.alerta = False
        self.buzzer_manual = False
        self.vibrador_manual = False
        self.ventilador_manual_hasta = None
        self.buzzer.value(0)
        self.vibrador.value(0)
        self.ventilador.value(0)
