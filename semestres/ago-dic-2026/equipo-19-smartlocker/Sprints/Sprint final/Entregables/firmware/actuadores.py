# ============================================
# Proyecto: SmartLocker
# Archivo: actuadores.py
# Objetivo: teclado y tres actuadores: buzzer, relevador y solenoide.
# Objetivo: Controlar el teclado, el buzzer y el relevador del solenoide.
# Equipo: Mora Vazquez Christian Omar (23241074); Muñoz Vázquez Cesar Adrián (23240346); Martínez Barcenas Carlos Enrique (23240394).
# Materia: Sistemas Programables - ISC TecNM León
# Semestre: ago-dic-2026
# ============================================
# ============================================================
# actuadores
# ============================================================

from machine import Pin, PWM
from time import sleep, ticks_ms
import configuracion

# HAL de actuadores:
# - Buzzer activo/PWM: GPIO 25.
# - Relevador activo en LOW: GPIO 23; conmuta la alimentación de 12 V.
# - Solenoide de 12 V: actuador de cierre, accionado mediante el relevador
#   durante SOLENOIDE_MS (1500 ms por defecto). No tiene GPIO propio.
# El teclado es un dispositivo de entrada y no se cuenta como actuador.
# Mapeo
TECLAS = [
    ["D", "C", "B", "A"],
    ["#", "9", "6", "3"],
    ["0", "8", "5", "2"],
    ["*", "7", "4", "1"],
]


class Actuadores:
    def __init__(self):
        self.buzzer = PWM(Pin(configuracion.BUZZER_PIN), freq=1000, duty=0)
        self.filas = [Pin(p, Pin.OUT) for p in configuracion.FILAS]
        self.cols = [Pin(p, Pin.IN, Pin.PULL_UP) for p in configuracion.COLS]
        for f in self.filas:
            f.on()

        self.relay = Pin(configuracion.RELAY_PIN, Pin.OUT)
        self._rele_off()
        self._alarma_continua = False

    def _rele_on(self):
        if configuracion.RELAY_ACTIVO_LOW:
            self.relay.off()
        else:
            self.relay.on()

    def _rele_off(self):
        if configuracion.RELAY_ACTIVO_LOW:
            self.relay.on()
        else:
            self.relay.off()

    def solenoide_pulso(self, ms=None):
        if ms is None:
            ms = configuracion.SOLENOIDE_MS
        self._rele_on()
        sleep(ms / 1000)
        self._rele_off()

    def beep(self, ms=80, veces=1, freq=1000):
        if self._alarma_continua:
            return
        self.buzzer.freq(freq)
        for _ in range(veces):
            self.buzzer.duty(512)
            sleep(ms / 1000)
            self.buzzer.duty(0)
            sleep(0.05)

    def alarma(self):
        if self._alarma_continua:
            return
        for _ in range(3):
            self.buzzer.freq(800)
            self.buzzer.duty(512)
            sleep(0.15)
            self.buzzer.duty(0)
            sleep(0.08)

    def alarma_luz_inicio(self):
        self._alarma_continua = True
        self.buzzer.duty(0)

    def alarma_luz_tick(self):
        if not self._alarma_continua:
            return
        fase = (ticks_ms() // 200) % 2
        self.buzzer.freq(1400)
        self.buzzer.duty(512 if fase == 0 else 0)

    def alarma_luz_fin(self):
        self._alarma_continua = False
        self.buzzer.duty(0)

    def leer_teclado(self):
        for i, f in enumerate(self.filas):
            f.off()
            for j, c in enumerate(self.cols):
                if c.value() == 0:
                    sleep(0.02)
                    if c.value() == 0:
                        while c.value() == 0:
                            pass
                        f.on()
                        return TECLAS[i][j]
            f.on()
        return None