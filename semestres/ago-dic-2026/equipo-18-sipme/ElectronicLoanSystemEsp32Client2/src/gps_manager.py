# ============================================
# Proyecto:  SIPME - Sistema Inteligente de Prestamo de Material Electronico
# Archivo:   gps_manager.py
# Objetivo:  Lee tramas NMEA del modulo GPS NEO-6M por UART2.
# Equipo:    Christian de Jesus Ramirez Ramos (23240405), Diego Sanchez Arista (23241079), Mauricio Fernando Salcedo Olivares (23241151)
# Materia:   Sistemas Programables — ISC TecNM León
# Semestre:  ago-dic-2026
# ============================================

from machine import Pin, UART
from micropyGPS import MicropyGPS

class GpsManager:
    def __init__(self, uart_num: int, tx: int, rx: int):
        self._gps = UART(uart_num, baudrate=9600, tx=Pin(tx), rx=Pin(rx))
        self._my_gps = MicropyGPS(-6)

    def _convertir_a_decimal(self, coord: list):
        grados = coord[0] + (coord[1] / 60.0)
        if coord[2] in ['S', 'W']:
            grados = -grados
        return grados

    def read(self):
        if self._gps.any():
            datos = self._gps.read()
            if datos:
                for byte in datos:
                    stat = self._my_gps.update(chr(byte))

                    if stat is not None:
                        if self._my_gps.valid:
                            lat = self._convertir_a_decimal(self._my_gps.latitude)
                            lon = self._convertir_a_decimal(self._my_gps.longitude)
                            print(f"Latitud: {lat:.6f}, Longitud: {lon:.6f}")