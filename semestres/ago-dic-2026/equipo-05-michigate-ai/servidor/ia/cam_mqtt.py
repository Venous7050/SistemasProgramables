"""
Proyecto: MichiGate AI - Sistema IoT de Control de Acceso Selectivo para Mascotas
Integrantes: Angel Ricardo Hernández Nava, Uriel Sebastián Herrera Hermosillo
Objetivo: Recepción y decodificación de tramas binarias RGB565 enviadas por la cámara ESP32-WROVER a través del broker MQTT.
"""
import time
import network
from machine import Pin, PWM, SPI, time_pulse_us
from umqtt.simple import MQTTClient
from mfrc522 import MFRC522

# --- Configuracion de Red ---
WIFI_SSID = "Mega_2.4G_A6A4"
WIFI_PASS = "QsEZSdtZ"
BROKER = "192.168.1.12"
CLIENT_ID = "esp32_michigate_devkit"

# --- Hardware ---
servo = PWM(Pin(4), freq=50)
trig = Pin(32, Pin.OUT)
echo = Pin(14, Pin.IN)
ir = Pin(27, Pin.IN)
buzzer = Pin(13, Pin.OUT, value=1)  # Arranca en 1 (silencio por logica inversa)
led_r = Pin(25, Pin.OUT)
led_g = Pin(26, Pin.OUT)
led_b = Pin(33, Pin.OUT)

spi = SPI(2, baudrate=1000000, polarity=0, phase=0, sck=Pin(18), mosi=Pin(23), miso=Pin(19))
rfid = MFRC522(spi, Pin(5), Pin(22))

def mover_servo(abrir):
    servo.duty_u16(4915 if abrir else 1638)

def set_led(color):
    c = color.lower()
    led_r.value(1 if c in ("rojo", "amarillo", "blanco") else 0)
    led_g.value(1 if c in ("verde", "amarillo", "blanco") else 0)
    led_b.value(1 if c in ("azul", "blanco") else 0)

def medir_cm():
    trig.value(0)
    time.sleep_us(2)
    trig.value(1)
    time.sleep_us(10)
    trig.value(0)
    dur = time_pulse_us(echo, 1, 30000)
    return round((dur * 0.0343) / 2, 1) if dur > 0 else -1

def on_msg(topic, msg):
    t = topic.decode()
    m = msg.decode().strip().lower()
    if t == "michigate/servo/cmd":
        mover_servo(m == "abrir")
    elif t == "michigate/led/cmd":
        set_led(m)
    elif t == "michigate/buzzer/cmd":
        buzzer.value(0 if m in ("1", "on", "activar") else 1)

# --- Conexion Wi-Fi y MQTT ---
wlan = network.WLAN(network.STA_IF)
wlan.active(True)
wlan.connect(WIFI_SSID, WIFI_PASS)
while not wlan.isconnected():
    time.sleep(0.5)

mover_servo(False)
set_led("apagar")
buzzer.value(1)

client = MQTTClient(CLIENT_ID, BROKER, port=1883)
client.set_callback(on_msg)
client.connect()
client.subscribe(b"michigate/servo/cmd")
client.subscribe(b"michigate/led/cmd")
client.subscribe(b"michigate/buzzer/cmd")
print("ESP32 conectado a Mosquitto:", BROKER)

t_ultra = 0
ultimo_uid = ""
t_uid = 0
estado_ir_anterior = None

while True:
    client.check_msg()

    # Sensor Infrarrojo en D27 (0 = obstruido, 1 = despejado)
    estado_ir = ir.value()
    if estado_ir != estado_ir_anterior:
        estado_ir_anterior = estado_ir
        msg_ir = b"1" if estado_ir == 0 else b"0"
        client.publish(b"michigate/ir", msg_ir)
        print("Infrarrojo D27:", "Obstruido" if estado_ir == 0 else "Despejado")

    # Lectura RFID
    (stat, tag_type) = rfid.request(rfid.REQIDL)
    if stat == rfid.OK:
        (stat, raw_uid) = rfid.anticoll()
        if stat == rfid.OK:
            uid = "".join("{:02X}".format(x) for x in raw_uid[:4])
            if uid != ultimo_uid or time.ticks_diff(time.ticks_ms(), t_uid) > 3000:
                ultimo_uid = uid
                t_uid = time.ticks_ms()
                client.publish(b"michigate/rfid", uid.encode())
                print("RFID enviado:", uid)

    # Lectura Ultrasonico cada 1 segundo
    if time.ticks_diff(time.ticks_ms(), t_ultra) > 1000:
        t_ultra = time.ticks_ms()
        dist = medir_cm()
        if dist > 0:
            client.publish(b"michigate/ultrason", str(dist).encode())

    time.sleep_ms(50)
