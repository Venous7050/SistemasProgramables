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
# Archivo: firmware/app.py

"""Coordinación del firmware sin dependencias de periféricos concretos."""

import config
from core import states
from core.clock import sleep_ms
from core.log import log


class App:
    """Aplicación de un solo uso.

    Contrato de componentes: setup(), update() y shutdown(), sin argumentos.
    El registro define el orden de setup/update; shutdown usa el inverso.
    shutdown debe ser seguro incluso si setup quedó incompleto y debe detener
    las salidas del componente antes de liberar sus recursos. No debe lanzar
    hasta haber intentado dejar sus actuadores en estado seguro.

    Los fallos son fatales: no se permite reiniciar la misma instancia.
    ERROR se conserva después del cierre para mantener visible el resultado.
    """

    def __init__(self, loop_interval_ms=config.LOOP_INTERVAL_MS):
        if not isinstance(loop_interval_ms, int) or loop_interval_ms < 0:
            raise ValueError("loop_interval_ms debe ser un entero no negativo")
        self.state = states.INIT
        self.loop_interval_ms = loop_interval_ms
        self._components = []
        self._started = []
        self._closed = False
        log("INFO", "Aplicación creada: INIT")

    def register(self, component):
        """Registrar antes de setup; no se permiten instancias duplicadas."""
        if self.state != states.INIT or self._closed:
            raise RuntimeError("El registro solo se permite en INIT")
        for existing in self._components:
            if existing is component:
                raise ValueError("Componente ya registrado")
        self._components.append(component)

    def _set_state(self, state):
        if self.state != state:
            log("INFO", "Estado: {} -> {}".format(self.state, state))
            self.state = state

    def _fail(self, error):
        self._set_state(states.ERROR)
        log("ERROR", str(error))
        self.shutdown()

    def setup(self):
        if self.state != states.INIT or self._closed:
            raise RuntimeError("setup requiere INIT")
        try:
            for component in self._components:
                # Incluir también el componente cuya inicialización falle.
                self._started.append(component)
                component.setup()
            self._set_state(states.READY)
        except BaseException as error:
            self._fail(error)
            raise

    def step(self):
        """Una iteración manual o del bucle; nunca duerme ni imprime por ciclo."""
        if self.state not in (states.READY, states.RUNNING) or self._closed:
            raise RuntimeError("step requiere READY o RUNNING")
        try:
            for component in self._started:
                component.update()
        except BaseException as error:
            self._fail(error)
            raise

    def run(self, max_cycles=None):
        """Ejecutar hasta interrupción o límite; cero inicializa y cierra."""
        if max_cycles is not None:
            if not isinstance(max_cycles, int) or max_cycles < 0:
                raise ValueError("max_cycles debe ser un entero no negativo")
        if self.state not in (states.INIT, states.READY) or self._closed:
            raise RuntimeError("run requiere INIT o READY")
        try:
            if self.state == states.INIT:
                self.setup()
            self._set_state(states.RUNNING)
            cycles = 0
            while self.state == states.RUNNING:
                if max_cycles is not None and cycles >= max_cycles:
                    break
                self.step()
                cycles += 1
                if self.state == states.RUNNING and (
                    max_cycles is None or cycles < max_cycles
                ):
                    sleep_ms(self.loop_interval_ms)
        except KeyboardInterrupt:
            log("INFO", "Interrupción solicitada")
        except BaseException as error:
            if self.state != states.ERROR:
                self._fail(error)
            raise
        finally:
            self.shutdown()

    def shutdown(self):
        """Cierre idempotente; un fallo no impide cerrar los demás componentes."""
        if self._closed:
            return
        self._closed = True
        while self._started:
            component = self._started.pop()
            try:
                component.shutdown()
            except BaseException as error:
                self._set_state(states.ERROR)
                log("ERROR", "Fallo durante cierre: {}".format(error))
        if self.state != states.ERROR:
            self._set_state(states.STOPPED)
        log("INFO", "Cierre finalizado ({})".format(self.state))
