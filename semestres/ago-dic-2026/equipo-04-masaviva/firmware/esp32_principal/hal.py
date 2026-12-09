# ==============================================================================
# Proyecto:    MasaViva - Incubadora inteligente de masa madre con IoT e IA
# Archivo:     HAL/esp32_principal/hal.py
# Objetivo:    Capa de Abstracción de Hardware (HAL). Aquí vive TODO lo que toca
#              pines del ESP32: sensores (DHT11, LDR, HC-SR04) y actuadores
#              (relé del calefactor, foco, LEDs y buzzer). La lógica de main.py nunca
#              usa Pin/ADC/PWM directo, solo llama a estas clases.
# Integrantes: Juan Pablo Mateo Vázquez Ortega       No. control: 23240446
#              Diego Alejandro Morales Vega          No. control: 22240344
#              Christopher Leonardo Troncoso Ponce   No. control: 23240378
# Materia:     Sistemas Programables - Instituto Tecnológico de León
# Grupo:       7D            Maestra: Tapia Ibarra Ma Verónica
# Fecha:       Diciembre 2026
# ==============================================================================
import machine
from machine import Pin, ADC, PWM
import dht
import time


def desactivar_brownout():
    """Apaga el detector de brownout del ESP32 (evita reinicios cuando el relé
    y el Wi-Fi jalan corriente al mismo tiempo)."""
    machine.mem32[0x3FF480D4] = 0


# ==============================================================================
# SENSORES
# ==============================================================================
class SensorDHT11:
    """Temperatura (°C) y humedad (%) del aire dentro de la incubadora."""

    def __init__(self, pin):
        self._sensor = dht.DHT11(Pin(pin, Pin.IN, Pin.PULL_UP))

    def leer(self):
        """Regresa (temperatura, humedad) o (None, None) si la lectura falla."""
        try:
            self._sensor.measure()
            return self._sensor.temperature(), self._sensor.humidity()
        except Exception:
            return None, None


class SensorLuz:
    """Módulo LDR por la salida analógica AO. Sirve para saber si la tapa
    está abierta (entra luz) o cerrada."""

    def __init__(self, pin):
        self._adc = ADC(Pin(pin))
        self._adc.atten(ADC.ATTN_11DB)      # rango completo 0 - 3.3 V
        self._adc.width(ADC.WIDTH_12BIT)    # valores de 0 a 4095

    def porcentaje(self):
        """0 % = oscuro, 100 % = mucha luz (el módulo baja el voltaje con luz)."""
        raw = self._adc.read()
        pct = int((4095 - raw) * 100 / 4095)
        return max(0, min(100, pct))


class SensorUltrasonico:
    """HC-SR04 montado arriba del frasco, apuntando hacia la masa."""

    def __init__(self, pin_trig, pin_echo):
        self._trig = Pin(pin_trig, Pin.OUT, value=0)
        self._echo = Pin(pin_echo, Pin.IN)

    def _medir_una_vez(self):
        self._trig.value(0)
        time.sleep_us(2)
        self._trig.value(1)
        time.sleep_us(10)                    # pulso de 10 us para disparar
        self._trig.value(0)
        dur = machine.time_pulse_us(self._echo, 1, 30000)
        if dur < 0:
            return None                      # no regresó el eco
        return (dur * 0.0343) / 2.0          # velocidad del sonido, ida y vuelta

    def distancia_cm(self, muestras=5):
        """Toma varias lecturas y regresa la MEDIANA. Con esto se quitan los
        brincos raros del sensor (rebotes en las paredes del frasco)."""
        lecturas = []
        for _ in range(muestras):
            d = self._medir_una_vez()
            if d is not None:
                lecturas.append(d)
            time.sleep_ms(30)                # dejar que se apague el eco anterior
        if not lecturas:
            return None
        lecturas.sort()
        return round(lecturas[len(lecturas) // 2], 1)


# ==============================================================================
# ACTUADORES
# ==============================================================================
class Rele:
    """Módulo de relé que prende/apaga el calefactor (plancha desarmada)."""

    def __init__(self, pin, activo_en_bajo=True):
        self._activo_en_bajo = activo_en_bajo
        # Arranca APAGADO para que el calefactor no se prenda al encender el ESP32
        self._pin = Pin(pin, Pin.OUT, value=1 if activo_en_bajo else 0)
        self.encendido = False

    def poner(self, encender):
        self.encendido = bool(encender)
        if self._activo_en_bajo:
            self._pin.value(0 if self.encendido else 1)
        else:
            self._pin.value(1 if self.encendido else 0)

    def encender(self):
        self.poner(True)

    def apagar(self):
        self.poner(False)


class Foco(Rele):
    """Foco del modo observación, en el otro canal del mismo módulo de relé.
    Es un Rele con temporizador: se prende por unos segundos y se apaga solo."""

    def __init__(self, pin, activo_en_bajo=True):
        super().__init__(pin, activo_en_bajo)
        self._apagar_en = 0                  # ticks_ms en que se tiene que apagar

    def encender_por(self, segundos):
        self.encender()
        self._apagar_en = time.ticks_add(time.ticks_ms(), segundos * 1000)

    def segundos_restantes(self):
        if not self.encendido:
            return 0
        return max(0, time.ticks_diff(self._apagar_en, time.ticks_ms()) // 1000)

    def revisar(self):
        """Se llama en cada vuelta del loop. Regresa True si se acaba de apagar solo."""
        if self.encendido and time.ticks_diff(time.ticks_ms(), self._apagar_en) >= 0:
            self.apagar()
            return True
        return False


class Semaforo:
    """Los 3 LEDs de estado: verde (óptimo), amarillo (calentando), rojo (alerta)."""

    def __init__(self, pin_verde, pin_amarillo, pin_rojo):
        self.verde = Pin(pin_verde, Pin.OUT, value=0)
        self.amarillo = Pin(pin_amarillo, Pin.OUT, value=0)
        self.rojo = Pin(pin_rojo, Pin.OUT, value=0)

    def poner(self, verde, amarillo, rojo):
        self.verde.value(1 if verde else 0)
        self.amarillo.value(1 if amarillo else 0)
        self.rojo.value(1 if rojo else 0)

    def parpadear(self, led, veces=3, ms=150):
        for _ in range(veces):
            led.value(1)
            time.sleep_ms(ms)
            led.value(0)
            time.sleep_ms(ms)


class Buzzer:
    """Buzzer pasivo con PWM (se le puede cambiar el tono)."""

    def __init__(self, pin):
        self._pwm = PWM(Pin(pin))
        self._pwm.duty(0)

    def sonar(self, frecuencia=1500, duracion_ms=150):
        self._pwm.freq(frecuencia)
        self._pwm.duty(512)
        time.sleep_ms(duracion_ms)
        self._pwm.duty(0)

    def callar(self):
        self._pwm.duty(0)

    def melodia_lista(self):
        """Tonito de 'masa lista' (sube de tono)."""
        for f in (1200, 1500, 1800, 2200):
            self.sonar(f, 120)
            time.sleep_ms(40)

    def aviso_pronto(self):
        """Dos pitidos cortos: 'ya falta poco'."""
        for _ in range(2):
            self.sonar(1600, 100)
            time.sleep_ms(120)
