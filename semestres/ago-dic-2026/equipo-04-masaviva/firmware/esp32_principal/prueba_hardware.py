# ==============================================================================
# Proyecto:    MasaViva - Incubadora inteligente de masa madre con IoT e IA
# Archivo:     HAL/esp32_principal/prueba_hardware.py
# Objetivo:    Probar cada componente por separado (LEDs, buzzer, relé con el
#              calefactor 90 s, foco, DHT11, LDR y HC-SR04) ANTES de conectar
#              Wi-Fi y MQTT. Se corre con Run en Thonny, no se guarda en el ESP32.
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

# Quitar el brownout (para que no se reinicie con el relé)
machine.mem32[0x3FF480D4] = 0

# ---------------- PINES (los mismos del proyecto) ----------------
ldr = ADC(Pin(34))
ldr.atten(ADC.ATTN_11DB)
ldr.width(ADC.WIDTH_12BIT)

led_verde    = Pin(14, Pin.OUT, value=0)
led_amarillo = Pin(27, Pin.OUT, value=0)
led_rojo     = Pin(12, Pin.OUT, value=0)

pin_rele = Pin(26, Pin.OUT, value=1)   # IN2 -> K2 plancha. 1 = apagado (activo en bajo)
pin_foco = Pin(33, Pin.OUT, value=1)   # IN1 -> K1 foco. 1 = apagado

buzzer = PWM(Pin(25))
buzzer.duty(0)

sensor_dht = dht.DHT11(Pin(4, Pin.IN, Pin.PULL_UP))

trig = Pin(5, Pin.OUT, value=0)
echo = Pin(18, Pin.IN)


# ---------------- FUNCIONES ----------------
def pitido(frec=1500, ms=200):
    buzzer.freq(frec)
    buzzer.duty(512)
    time.sleep_ms(ms)
    buzzer.duty(0)


def leer_luz():
    raw = ldr.read()
    pct = int((4095 - raw) * 100 / 4095)
    return raw, max(0, min(100, pct))


def medir_distancia():
    trig.value(0)
    time.sleep_us(2)
    trig.value(1)
    time.sleep_us(10)
    trig.value(0)
    dur = machine.time_pulse_us(echo, 1, 30000)
    if dur < 0:
        return None
    return round((dur * 0.0343) / 2, 1)


def leer_dht():
    try:
        sensor_dht.measure()
        return sensor_dht.temperature(), sensor_dht.humidity()
    except Exception as e:
        print("   error DHT11:", e)
        return None, None


# ==============================================================
# PRUEBAS UNA POR UNA
# ==============================================================
print("\n===== PRUEBA DE HARDWARE MASAVIVA =====\n")

# 1. LEDs
print("1) LEDs: deben prender verde, amarillo y rojo uno por uno")
for nombre, led in [("verde", led_verde), ("amarillo", led_amarillo), ("rojo", led_rojo)]:
    print("   prendiendo", nombre)
    led.value(1)
    time.sleep(1)
    led.value(0)
print("   listo\n")

# 2. Buzzer
print("2) Buzzer: deben sonar 3 tonos (grave, medio, agudo)")
for f in [1000, 1800, 2500]:
    pitido(f, 300)
    time.sleep_ms(200)
print("   listo\n")

# 3. Relé
print("3) Relé: va a prender la plancha 90 segundos para ver si calienta")
print("   OJO: la plancha se va a poner caliente, no la toques directo")
input("   Presiona ENTER para probar el relé...")
pin_rele.value(0)   # relé ON
try:
    for seg in range(90, 0, -1):
        print("   relé ON - quedan", seg, "seg")
        time.sleep(1)
finally:
    pin_rele.value(1)   # relé OFF (se apaga aunque le des Stop a medias)
print("   relé OFF - acerca la mano a la plancha (sin tocar) a ver si está caliente")
print("   listo\n")

# 3b. Foco (canal K1 del mismo módulo)
print("3b) Foco: se prende 5 segundos y el LDR debe subir mucho")
input("   Presiona ENTER para probar el foco...")
pin_foco.value(0)   # foco ON
try:
    time.sleep(2)
    print("   luz con el foco prendido: {} %".format(leer_luz()[1]))
    time.sleep(3)
finally:
    pin_foco.value(1)   # foco OFF
print("   foco OFF - si la luz pasó del 75 % por eso existe el modo observación")
print("   listo\n")

# 4. Sensores en un solo vistazo
print("4) Sensores (una lectura):")
t, h = leer_dht()
print("   DHT11 ->", "Temp: {} C | Hum: {} %".format(t, h) if t is not None else "SIN LECTURA (revisa DATA en D4 y VCC a 3V3)")

raw, pct = leer_luz()
print("   LDR   -> raw: {} | luz: {} %".format(raw, pct))

d = medir_distancia()
print("   HC-SR04 ->", "{} cm".format(d) if d is not None else "SIN LECTURA (revisa TRIG D5, ECHO D18 y VCC a 5V)")
print()

# ==============================================================
# LECTURA CONTINUA (para ir moviendo cosas y ver si cambian)
# - Tapa el LDR con la mano / alúmbralo con la lámpara del cel
# - Pon la mano frente al HC-SR04 a distintas distancias
# - Sopla o agarra el DHT11 para que suba la temp
# Ctrl+C para salir
# ==============================================================
print("5) Lectura continua cada 2 seg (Ctrl+C para salir)\n")
try:
    while True:
        t, h = leer_dht()
        raw, pct = leer_luz()
        d = medir_distancia()
        print("Temp: {} C | Hum: {} % | Luz: {} % (raw {}) | Dist: {} cm".format(
            t, h, pct, raw, d if d is not None else "--"))
        time.sleep(2)   # el DHT11 no aguanta leer más rápido que ~1 seg
except KeyboardInterrupt:
    pin_rele.value(1)
    pin_foco.value(1)
    led_verde.value(0)
    led_amarillo.value(0)
    led_rojo.value(0)
    buzzer.duty(0)
    print("\nPrueba terminada, todo apagado.")
