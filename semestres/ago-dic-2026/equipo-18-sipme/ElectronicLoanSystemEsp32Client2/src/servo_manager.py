# ============================================
# Proyecto:  SIPME - Sistema Inteligente de Prestamo de Material Electronico
# Archivo:   servo_manager.py
# Objetivo:  Controla por PWM los servomotores de rotacion continua de 360 grados.
# Equipo:    Christian de Jesus Ramirez Ramos (23240405), Diego Sanchez Arista (23241079), Mauricio Fernando Salcedo Olivares (23241151)
# Materia:   Sistemas Programables — ISC TecNM León
# Semestre:  ago-dic-2026
# ============================================

# importamos Pin para seleccionar la salida, PWM para generar el pulso y time para pausas
import time
from machine import Pin, PWM


class ServoManager:
    """Convierte un angulo en la duracion de pulso esperada por el servomotor."""

    def __init__(self, pin, freq=50):
        """
        Guarda la configuracion del pin y lo mantiene en nivel bajo hasta que
        se solicite un movimiento, evitando pulsos PWM por defecto al iniciar.
        """
        self._pin_num = pin
        self._freq = freq
        self._servo = None
        self._servo_deg = 90
        Pin(pin, Pin.OUT, value=0)

    def _ensure_pwm(self):
        if self._servo is None:
            self._servo = PWM(Pin(self._pin_num), freq=self._freq)

    def stop(self):
        if self._servo is not None:
            try:
                self._servo.duty_ns(0)
                self._servo.deinit()
            finally:
                self._servo = None
        Pin(self._pin_num, Pin.OUT, value=0)

    def get_deg(self):
        """Devuelve el ultimo angulo enviado al servo."""
        return self._servo_deg

    def update_deg(self, deg: int):
        """
        Limitamos el valor al recorrido fisico de 0 a 180 grados y lo mapeamos
        linealmente a pulsos de 1 a 2 milisegundos expresados en nanosegundos.
        """
        deg = max(0, min(360, deg))
        print("Hola")
        ton_ns = int(1_000_000 + (deg * 1_000_000 / 180))
        self._ensure_pwm()
        self._servo.duty_ns(ton_ns)
        self._servo_deg = deg

    def rotate_turns(self, turns: float, direction: int = 1, sec_per_turn: float = 1.0):
        """
        Gira un servo de rotacion continua (360) un numero de vueltas en una direccion.

        turns: numero de vueltas completas (ej. 1, 3, 0.5).
        direction: 1 para un sentido (180), -1 para el sentido contrario (0).
        sec_per_turn: segundos que tarda el servo en dar 1 vuelta completa.
        """
        if turns <= 0 or sec_per_turn <= 0:
            self.stop()
            return

        if direction not in (1, -1):
            raise ValueError("direction debe ser 1 o -1")

        # En servos 360: ~1.0 ms (0) y ~2.0 ms (180) son giro maximo; ~1.5 ms (90) detiene
        deg = 180 if direction == 1 else 0

        try:
            self.update_deg(deg)
            time.sleep(turns * sec_per_turn)
        finally:
            self.update_deg(90)
            time.sleep_ms(50)
            self.stop()
