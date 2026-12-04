# ============================================
# Proyecto: SmartLocker
# Archivo: sensores.py
# Objetivo: Leer temperatura, humedad, distancia y nivel de luz.
# Equipo: Mora Vazquez Christian Omar (23241074); Muñoz Vázquez Cesar Adrián (23240346); Martínez Barcenas Carlos Enrique (23240394).
# Materia: Sistemas Programables - ISC TecNM León
# Semestre: ago-dic-2026
# ============================================
# ============================================================
# sensores
# Ultrasonico: < 9 cm = hay paquete | >= 9 cm = no hay paquete
# ============================================================

from machine import Pin, time_pulse_us
from time import sleep_us
import dht
import configuracion


class Sensores:
    def __init__(self):
        self.dht = dht.DHT11(Pin(configuracion.DHT_PIN))
        self.trig = Pin(configuracion.TRIG_PIN, Pin.OUT)
        self.echo = Pin(configuracion.ECHO_PIN, Pin.IN)
        self.ldr = Pin(configuracion.LDR_PIN, Pin.IN)

        self.temp = 0
        self.hum = 0
        self.dist = -1.0
        self.hay_luz = False
        self.ocupado = False

    def leer_dht(self):
        try:
            self.dht.measure()
            self.temp = self.dht.temperature()
            self.hum = self.dht.humidity()
        except Exception as e:
            print("Error DHT11:", e)
        return self.temp, self.hum

    def leer_distancia(self):
        self.trig.off()
        sleep_us(2)
        self.trig.on()
        sleep_us(10)
        self.trig.off()

        try:
            t = time_pulse_us(self.echo, 1, 30000)
            if t < 0:
                self.dist = -1.0
                self.ocupado = False
                print("Distancia: error | No hay paquete")
            else:
                self.dist = (t * 0.0343) / 2
                if self.dist < configuracion.DIST_OCUPADO_MAX_CM:
                    self.ocupado = True
                    print("Distancia: {:.1f} cm | Hay paquete".format(self.dist))
                else:
                    self.ocupado = False
                    print("Distancia: {:.1f} cm | No hay paquete".format(self.dist))
        except Exception as e:
            self.dist = -1.0
            self.ocupado = False
            print("Error ultrasonico:", e)

        return self.dist

    def leer_ldr(self):
        v = self.ldr.value()
        if configuracion.LDR_LUZ_ES_0:
            self.hay_luz = v == 0
        else:
            self.hay_luz = v == 1
        return self.hay_luz

    def leer_todo(self):
        self.leer_dht()
        self.leer_distancia()
        self.leer_ldr()