# ============================================
# Proyecto:  SIPME - Sistema Inteligente de Prestamo de Material Electronico
# Archivo:   humidity_manager.py
# Objetivo:  Lee temperatura y humedad relativa desde el sensor digital DHT11.
# Equipo:    Christian de Jesus Ramirez Ramos (23240405), Diego Sanchez Arista (23241079), Mauricio Fernando Salcedo Olivares (23241151)
# Materia:   Sistemas Programables — ISC TecNM León
# Semestre:  ago-dic-2026
# ============================================

"""Lee la temperatura y la humedad mediante un sensor DHT11."""

import dht
import machine


class HumidityManager:
    """Administra el DHT11 y conserva su última medición válida."""

    def __init__(self, humid_pin):
        """Conecta el DHT11 al GPIO indicado e inicializa las lecturas."""
        self._humid_pin = humid_pin
        self._humid = dht.DHT11(machine.Pin(humid_pin))
        self._last_temp = 0
        self._last_humidity = 0

    def read_temperature(self):
        """Mide y devuelve la temperatura en grados Celsius.

        Si el sensor falla, se informa el error y se devuelve la última
        temperatura obtenida correctamente.
        """
        try:
            self._measure()
            self._last_temp = self._humid.temperature()
        except Exception as e:
            print("dht temp error", e)
        return self._last_temp

    def _measure(self):
        """Solicita al DHT11 que actualice sus valores internos."""
        self._humid.measure()

    def read_humidity(self):
        """Mide y devuelve la humedad relativa en porcentaje.

        Ante un error se conserva el último valor válido, evitando que una
        lectura aislada interrumpa el ciclo principal.
        """
        try:
            self._measure()
            self._last_humidity = self._humid.humidity()
        except Exception as e:
            print("dht humid error", e)
        return self._last_humidity

    def read_humidty(self):
        """Alias de compatibilidad para read_humidity."""
        return self.read_humidity()
