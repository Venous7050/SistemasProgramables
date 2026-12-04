# PROYECTO: MotoSOS
# MATERIA: Sistemas Programables
# INTEGRANTES:
# Alan Mauricio Martínez Coronado — 23240005
# Emmanuel Alejandro García Silva — 23240007
# Cristobal Guerrero Fernandez — 23240014
# OBJETIVO: Maquina de estados de impacto, cancelacion y confirmacion.
try:
    import utime as time
except ImportError:
    import time
import config


def _transcurrido(a, b):
    if hasattr(time, 'ticks_diff'):
        return time.ticks_diff(a, b)
    return a - b


class GestorEmergencias:
    """Maquina de estados: NORMAL, IMPACTO_DETECTADO, PREALERTA, CANCELADA, CONFIRMADA.

    El umbral (1.5 G) es el mismo que el original: es experimental y
    puede activarse en movimientos normales. No diagnostica accidentes.
    """
    def __init__(self):
        self.pendiente = False
        self.inicio = None
        self.ultimo_fin = None
        self.inmunidad_ms = 0
        self.armado = True
        self.estado = 'NORMAL'
        self.incidente_id = None
        self.contador_incidentes = 0

    def tiempo_restante_ms(self, ahora):
        if not self.pendiente or self.inicio is None:
            return 0
        restante = config.VENTANA_CANCELACION_MS - _transcurrido(ahora, self.inicio)
        return restante if restante > 0 else 0

    def estado_actual(self, ahora):
        if self.pendiente:
            restante = self.tiempo_restante_ms(ahora)
            fase = 'IMPACTO_DETECTADO' if _transcurrido(ahora, self.inicio) == 0 else 'PREALERTA'
            return {
                'estado': fase,
                'pendiente': True,
                'incidente_id': self.incidente_id,
                'tiempo_restante_ms': restante,
                'ventana_ms': config.VENTANA_CANCELACION_MS,
            }
        dentro_inmunidad = (self.ultimo_fin is not None and
                            _transcurrido(ahora, self.ultimo_fin) < self.inmunidad_ms)
        if not dentro_inmunidad and self.estado in ('CANCELADA', 'CONFIRMADA'):
            self.estado = 'NORMAL'
        return {
            'estado': self.estado,
            'pendiente': False,
            'incidente_id': self.incidente_id,
            'tiempo_restante_ms': 0,
            'ventana_ms': config.VENTANA_CANCELACION_MS,
        }

    def actualizar(self, fuerza_g, boton_presionado, ahora, bloqueo_manual=False):
        """Devuelve evento o None; no ejecuta llamadas de red."""
        if self.pendiente:
            self.estado = 'PREALERTA'
            if boton_presionado:
                return self._finalizar('FALSA ALARMA: CANCELADA POR EL PILOTO', ahora,
                                       config.INMUNIDAD_CANCELACION_MS, 'CANCELADA')
            if _transcurrido(ahora, self.inicio) >= config.VENTANA_CANCELACION_MS:
                return self._finalizar('EMERGENCIA_CONFIRMADA', ahora,
                                       config.INMUNIDAD_CONFIRMACION_MS, 'CONFIRMADA')
            return None

        dentro_inmunidad = (self.ultimo_fin is not None and
                            _transcurrido(ahora, self.ultimo_fin) < self.inmunidad_ms)
        if not dentro_inmunidad and self.estado in ('CANCELADA', 'CONFIRMADA'):
            self.estado = 'NORMAL'

        if fuerza_g is None or bloqueo_manual:
            return None
        if fuerza_g < config.UMBRAL_REARME_G:
            self.armado = True
        if self.armado and not dentro_inmunidad and fuerza_g > config.UMBRAL_IMPACTO_G:
            self.pendiente = True
            self.armado = False
            self.inicio = ahora
            self.contador_incidentes += 1
            self.incidente_id = 'inc-{}-{}'.format(self.contador_incidentes, ahora)
            self.estado = 'IMPACTO_DETECTADO'
            return 'IMPACTO_DETECTADO'
        return None

    def cancelar_remoto(self, ahora, incidente_id=None):
        if (not self.pendiente or
                _transcurrido(ahora, self.inicio) >= config.VENTANA_CANCELACION_MS):
            return None
        if incidente_id and self.incidente_id and incidente_id != self.incidente_id:
            return None
        return self._finalizar('FALSA ALARMA: CANCELADA POR APP', ahora,
                               config.INMUNIDAD_CANCELACION_MS, 'CANCELADA')

    def _finalizar(self, evento, ahora, inmunidad, nuevo_estado='NORMAL'):
        self.pendiente = False
        self.ultimo_fin = ahora
        self.inmunidad_ms = inmunidad
        self.estado = nuevo_estado
        return evento
