"""
Proyecto: MichiGate AI - Sistema IoT de Control de Acceso Selectivo para Mascotas
Integrantes: Angel Ricardo Hernández Nava, Uriel Sebastián Herrera Hermosillo
Objetivo: Capa HAL en MicroPython para lectura de sensores (HC-SR04, FC-51, RC522) y control seguro de actuadores (cerradura 12V, buzzer y LED RGB) vía MQTT.
"""
import time
import network
import machine
from machine import Pin, SPI, time_pulse_us
from mfrc522 import MFRC522
from umqtt.simple import MQTTClient

# --- 1. Configuracion de Red (debe coincidir con COM8 e ipconfig de tu laptop) ---
WIFI_SSID = "Mega_2.4G_A6A4"
WIFI_PASS = "QsEZSdtZ"
BROKER = "192.168.1.13"
PORT = 1883
CLIENT_ID = "esp32_michigate_devkit"

# --- 2. Control de Relevador (5V + resistencias en IN) y Selenoide 12V (GPIO 13) ---
TIEMPO_MAX_SELENOIDE_MS = 4500
rele = Pin(13, Pin.IN)
puerta_abierta = False
tiempo_apertura = 0

def activar_rele(estado):
    global puerta_abierta, tiempo_apertura
    if estado:
        rele.init(Pin.OUT, value=0)
        tiempo_apertura = time.ticks_ms()
    else:
        rele.init(Pin.IN)
    puerta_abierta = estado

# Garantiza pestillo cerrado desde el primer milisegundo al energizar
activar_rele(False)

def mover_servo(abrir):
    if abrir:
        activar_rele(True)
        print("Puerta ABIERTA (relevador activo - selenoide energizado)")
    else:
        activar_rele(False)
        print("Puerta CERRADA (relevador apagado - pestillo cerrado)")

def reiniciar_placa(motivo="Reinicio solicitado"):
    print(motivo)
    mover_servo(False)
    time.sleep_ms(250)
    machine.reset()

# --- 3. Perifericos del ESP32-DevKit ---
buzzer = Pin(21, Pin.OUT)
buzzer.value(0)

led_r = Pin(25, Pin.OUT)
led_g = Pin(26, Pin.OUT)
led_b = Pin(33, Pin.OUT)

def set_rgb(r, g, b):
    led_r.value(1 if r else 0)
    led_g.value(1 if g else 0)
    led_b.value(1 if b else 0)

def aviso_suave_gato():
    for _ in range(2):
        buzzer.value(1)
        time.sleep_ms(80)
        buzzer.value(0)
        time.sleep_ms(80)

# Destello azul de inicio + ventana de 5 s para poder entrar con Thonny si conectas USB
set_rgb(0, 0, 1)
time.sleep(5)
set_rgb(0, 0, 0)

# Watchdog: reinicia automaticamente el ESP32 si cualquier socket se congela mas de 15 s
wdt = machine.WDT(timeout=15000)

# Sensor Ultrasonico HC-SR04 (Trig=32, Echo=14 con divisor de voltaje)
trig = Pin(32, Pin.OUT)
echo = Pin(14, Pin.IN)

def medir_cm():
    trig.value(0)
    time.sleep_us(2)
    trig.value(1)
    time.sleep_us(10)
    trig.value(0)
    duracion = time_pulse_us(echo, 1, 30000)
    if duracion <= 0:
        return None
    return round((duracion * 0.0343) / 2, 1)

# Sensor Infrarrojo FC-51 (OUT=27)
ir_sensor = Pin(27, Pin.IN)

# Lector RFID MFRC522 (SDA/CS=5, SCK=18, MOSI=23, MISO=19, RST=22)
try:
    rdr = MFRC522(sck=18, mosi=23, miso=19, rst=22, cs=5)
except TypeError:
    spi = SPI(2, baudrate=2500000, polarity=0, phase=0, sck=Pin(18), mosi=Pin(23), miso=Pin(19))
    rdr = MFRC522(spi, Pin(22), Pin(5))

# --- 4. Conexion Wi-Fi y MQTT ---
def conectar_wifi():
    wlan = network.WLAN(network.STA_IF)
    ciclos = 0
    while True:
        wdt.feed()
        try:
            try:
                wlan.disconnect()
            except Exception:
                pass
            wlan.active(False)
            time.sleep(0.5)
            wlan.active(True)
            time.sleep(0.5)
            wlan.connect(WIFI_SSID, WIFI_PASS)
            intentos = 0
            while not wlan.isconnected() and intentos < 30:
                wdt.feed()
                time.sleep(0.5)
                intentos += 1
            if wlan.isconnected():
                print("Wi-Fi conectado:", wlan.ifconfig()[0])
                return wlan
            ciclos += 1
            if ciclos >= 2:
                reiniciar_placa("Sin Wi-Fi tras 2 ciclos, reiniciando DevKit...")
        except OSError as e:
            reiniciar_placa("Error modulo Wi-Fi: " + str(e))

def on_message(topic, msg):
    t = topic.decode().strip()
    m = msg.decode().strip().lower()
    print("MQTT recibido:", t, "->", m)

    if t == "michigate/servo/cmd":
        if m in ("abrir", "open", "1", "true", "on"):
            mover_servo(True)
        elif m in ("cerrar", "close", "0", "false", "off"):
            mover_servo(False)
        elif m in ("reset", "reiniciar"):
            reiniciar_placa("Reinicio remoto recibido por MQTT")

    elif t == "michigate/system/cmd":
        if m in ("reset", "reiniciar", "reset_devkit"):
            reiniciar_placa("Reinicio general recibido por MQTT")

    elif t == "michigate/led/cmd":
        if m == "verde":
            set_rgb(0, 1, 0)
        elif m == "rojo":
            set_rgb(1, 0, 0)
        elif m == "azul":
            set_rgb(0, 0, 1)
        elif m == "apagar":
            set_rgb(0, 0, 0)

    elif t == "michigate/buzzer/cmd":
        if m in ("aviso", "alerta", "1", "true"):
            aviso_suave_gato()

def conectar_mqtt():
    c = MQTTClient(CLIENT_ID, BROKER, port=PORT, keepalive=30)
    c.set_callback(on_message)
    intentos = 0
    while True:
        wdt.feed()
        try:
            c.connect()
            c.subscribe(b"michigate/servo/cmd")
            c.subscribe(b"michigate/system/cmd")
            c.subscribe(b"michigate/led/cmd")
            c.subscribe(b"michigate/buzzer/cmd")
            set_rgb(0, 1, 0)  # LED verde: conectado y listo
            print("ESP32-DevKit conectado a Mosquitto:", BROKER)
            return c
        except Exception as e:
            intentos += 1
            set_rgb(0, 0, 1)
            print("Esperando a Mosquitto:", e)
            if intentos >= 10:
                reiniciar_placa("Mosquitto no responde tras 10 intentos, reiniciando DevKit...")
            time.sleep(2)

wlan = conectar_wifi()
client = conectar_mqtt()

ultimo_ultrason = 0
ultimo_rfid = 0
ultimo_uid = ""
ultimo_ir = -1
ultimo_ping = time.ticks_ms()
errores_consecutivos = 0

# --- 5. Bucle Principal ---
while True:
    try:
        wdt.feed()
        client.check_msg()
        ahora = time.ticks_ms()

        # Mantener viva la sesion MQTT ante periodos sin comandos
        if time.ticks_diff(ahora, ultimo_ping) >= 15000:
            ultimo_ping = ahora
            client.ping()

        # Cierre automatico de proteccion del selenoide tras 4.5 segundos
        if puerta_abierta and time.ticks_diff(ahora, tiempo_apertura) >= TIEMPO_MAX_SELENOIDE_MS:
            mover_servo(False)

        # Publicar distancia ultrasonica cada 600 ms
        if time.ticks_diff(ahora, ultimo_ultrason) >= 600:
            ultimo_ultrason = ahora
            dist = medir_cm()
            if dist is not None:
                client.publish(b"michigate/ultrason", str(dist).encode())

        # Publicar cambio en sensor infrarrojo FC-51
        estado_ir = ir_sensor.value()
        if estado_ir != ultimo_ir:
            ultimo_ir = estado_ir
            client.publish(b"michigate/ir", str(estado_ir).encode())

        # Lectura de tarjeta/llavero RFID con antirebote de 2 segundos
        (stat, tag_type) = rdr.request(rdr.REQIDL)
        if stat == rdr.OK:
            (stat, raw_uid) = rdr.anticoll()
            if stat == rdr.OK:
                uid = "{:02X}{:02X}{:02X}{:02X}".format(raw_uid[0], raw_uid[1], raw_uid[2], raw_uid[3])
                if uid != ultimo_uid or time.ticks_diff(ahora, ultimo_rfid) >= 2000:
                    ultimo_uid = uid
                    ultimo_rfid = ahora
                    print("RFID detectado:", uid)
                    client.publish(b"michigate/rfid", uid.encode())

        errores_consecutivos = 0

    except Exception as e:
        errores_consecutivos += 1
        print("Reconectando DevKit:", e)
        mover_servo(False)
        set_rgb(1, 0, 0)
        if errores_consecutivos >= 3:
            reiniciar_placa("3 errores consecutivos en bucle, reiniciando DevKit...")
        time.sleep(1)
        if not wlan.isconnected():
            wlan = conectar_wifi()
        client = conectar_mqtt()

    time.sleep_ms(50)