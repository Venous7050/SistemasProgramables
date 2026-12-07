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
# Archivo: firmware/hal/pump_relay.py

"""Bomba con alimentación externa y relé digital, sin PWM.

La ESP32 controla únicamente la entrada lógica del módulo, compatible con
3.3 V; nunca alimentar la bobina desde el GPIO. Comprobar primero con la bomba
desconectada de los contactos. El software no controla los pines antes del
inicio de MicroPython ni garantiza ausencia de pulsos durante un reinicio.
"""


class PumpRelay:
    def __init__(self, pin, active_low, max_on_ms,
                 pin_factory=None, clock=None):
        # No se importa machine ni se toca hardware al construir el componente.
        self._pin_number = pin
        self._active_low = active_low
        self._max_on_ms = max_on_ms
        self._pin_factory = pin_factory
        self._clock = clock
        self._pin = None
        self._initialized = False
        self._closed = False
        self._is_on = False
        self._needs_off = False
        self._on_since = None

    @property
    def is_on(self):
        """Estado lógico solicitado; no mide corriente, contactos ni caudal."""
        return self._is_on

    def init(self):
        if self._closed:
            raise RuntimeError("Bomba cerrada; crear una nueva instancia")
        if self._initialized:
            return
        if type(self._pin_number) is not int or self._pin_number < 0:
            raise ValueError("Configurar un GPIO de salida válido para la placa")
        if type(self._active_low) is not bool:
            raise ValueError("active_low debe ser booleano")
        if type(self._max_on_ms) is not int or self._max_on_ms <= 0:
            raise ValueError("max_on_ms debe ser un entero positivo")
        if self._clock is None:
            import time
            self._clock = time
        # ticks_diff solo es inequívoco dentro de medio período del contador.
        half_period = (self._clock.ticks_add(0, -1) + 1) // 2
        if self._max_on_ms >= half_period:
            raise ValueError("max_on_ms excede el rango seguro de ticks_diff")
        if self._pin_factory is None:
            from machine import Pin
            self._pin_factory = Pin
        # El puerto valida existencia/capacidad del GPIO; el usuario debe
        # verificar además los pines reservados de su modelo de placa.
        # Sin fallback a una salida sin valor inicial seguro.
        self._pin = self._pin_factory(
            self._pin_number, self._pin_factory.OUT, value=self._off_level())
        self._initialized = True

    def _off_level(self):
        return 1 if self._active_low else 0

    def on(self):
        if not self._initialized or self._closed:
            raise RuntimeError("Inicializar la bomba antes de activarla")
        if self._is_on:
            return  # No renueva el límite de activación continua.
        try:
            self._on_since = self._clock.ticks_ms()
            # Si value falla, la salida podría haber cambiado igualmente.
            self._needs_off = True
            self._pin.value(1 - self._off_level())
            self._is_on = True
        except BaseException:
            self.off()
            raise

    def off(self):
        if self._pin is not None and (self._is_on or self._needs_off):
            self._pin.value(self._off_level())
        # Si la escritura falla, conservar el estado para reintentar el cierre.
        self._is_on = False
        self._needs_off = False
        self._on_since = None

    def update(self):
        if not self._initialized or self._closed:
            raise RuntimeError("update requiere una bomba inicializada")
        if not self._is_on:
            return
        try:
            elapsed = self._clock.ticks_diff(
                self._clock.ticks_ms(), self._on_since)
            if elapsed >= self._max_on_ms or elapsed < 0:
                self.off()
        except BaseException:
            self.off()
            raise

    def deinit(self):
        """Mantener GPIO como salida inactiva; no dejarlo flotante como entrada.

        Pin no tiene deinit portable. Se conserva su referencia y la salida
        inactiva hasta reinicio/reconfiguración. Un error permite reintentar.
        """
        if self._closed:
            return
        if self._pin is not None:
            self._needs_off = True
        self.off()
        self._initialized = False
        self._closed = True

    # Adaptadores del contrato real de App, sin modificar su ciclo principal.
    def setup(self):
        self.init()

    def shutdown(self):
        self.deinit()
