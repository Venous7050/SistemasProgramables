# ============================================
# Proyecto:  SIPME - Sistema Inteligente de Prestamo de Material Electronico
# Archivo:   spi_manager.py
# Objetivo:  Configura el bus hardware SPI para la pantalla TFT ST7735.
# Equipo:    Christian de Jesus Ramirez Ramos (23240405), Diego Sanchez Arista (23241079), Mauricio Fernando Salcedo Olivares (23241151)
# Materia:   Sistemas Programables — ISC TecNM León
# Semestre:  ago-dic-2026
# ============================================

from machine import SPI, Pin

class SpiManager:
    def __init__(self, a0: int, sck: int, mosi: int):
        self._spi = SPI(
            a0,
            baudrate=20000000,
            polarity=0,
            phase=0,
            sck=Pin(sck),
            mosi=Pin(mosi)
        )

    def get_spi(self):
        return self._spi