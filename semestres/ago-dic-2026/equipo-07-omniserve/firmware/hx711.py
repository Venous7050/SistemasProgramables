"""
Proyecto: OmniServe - Sistema Dispensador Automatizado
Materia: Sistemas Programables
Equipo: 07
Integrantes: Diego Jahzeel Méndez Martínez (23240829), Joshua Maximiliano Anguiano Contreras (23240329)
Archivo: hx711.py (Driver MicroPython para celda de carga HX711)

Objetivo:
Proporcionar la interfaz de bajo nivel en MicroPython para comunicarse con el 
módulo amplificador HX711, permitiendo la lectura de valores crudos, calibración 
de cero (tara) y conversión a unidades de peso en gramos.
"""

from machine import Pin
import time


class HX711:
    def __init__(self, d_out, pd_sck, gain=128):
        self.pSCK = Pin(pd_sck, mode=Pin.OUT)
        self.pOUT = Pin(d_out, mode=Pin.IN)
        self.pSCK.value(0)

        self.GAIN = 0
        self.OFFSET = 0
        self.SCALE = 1

        self.set_gain(gain)

    def set_gain(self, gain=128):
        if gain == 128:
            self.GAIN = 1
        elif gain == 64:
            self.GAIN = 3
        elif gain == 32:
            self.GAIN = 2
        self.read_raw()

    def is_ready(self):
        return self.pOUT.value() == 0

    def read_raw(self):
        while not self.is_ready():
            time.sleep_us(10)

        count = 0
        for _ in range(24):
            self.pSCK.value(1)
            count = count << 1
            self.pSCK.value(0)
            if self.pOUT.value():
                count += 1

        for _ in range(self.GAIN):
            self.pSCK.value(1)
            self.pSCK.value(0)

        # Conversión de complemento a dos (24 bits con signo)
        if count & 0x800000:
            count -= 0x1000000

        return count

    def read_average(self, times=10):
        total = 0
        for _ in range(times):
            total += self.read_raw()
        return total / times

    def tare(self, times=15):
        self.OFFSET = self.read_average(times)

    def set_scale(self, scale):
        self.SCALE = scale

    def read(self, times=5):
        value = self.read_average(times) - self.OFFSET
        return value / self.SCALE