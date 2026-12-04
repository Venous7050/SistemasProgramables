# ============================================
# Proyecto:  SIPME - Sistema Inteligente de Prestamo de Material Electronico
# Archivo:   buzzer_manager.py
# Objetivo:  Controla el zumbador piezoelectrico para alertas sonoras y tonos PWM.
# Equipo:    Christian de Jesus Ramirez Ramos (23240405), Diego Sanchez Arista (23241079), Mauricio Fernando Salcedo Olivares (23241151)
# Materia:   Sistemas Programables — ISC TecNM León
# Semestre:  ago-dic-2026
# ============================================

from machine import Pin, PWM

class BuzzerManeger:
    def __init__(self, pin):
        self._buzzer = Pin(pin, Pin.OUT)

    def on(self):
        self._buzzer.value(1)

    def off(self):
        self._buzzer.value(0)