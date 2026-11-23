import machine
from machine import Pin, ADC, PWM
import network
import dht
import time
import ubinascii
import ujson
import urequests
import ntptime
import gc
from umqtt.simple import MQTTClient

# ==============================================================================
# 1. DESACTIVAR DETECTOR DE BROWNOUT (Evita reinicios con Wi-Fi + Relé)
# ==============================================================================
machine.mem32[0x3FF480D4] = 0

# ==============================================================================
# 2. CONFIGURACIÓN DE WI-FI, FIREBASE Y MQTT
# ==============================================================================
WIFI_SSID = "Nothing Phone (3)"
WIFI_PASS = "123456789"

FIREBASE_URL = "https://masaviva-27ba5-default-rtdb.firebaseio.com"
INTERVALO_FIREBASE_MS = 10000  # Guardar y sincronizar con Firebase cada 10 segundos

MQTT_BROKER = "test.mosquitto.org"
MQTT_PORT   = 1883
CLIENT_ID   = b"masaviva_" + ubinascii.hexlify(machine.unique_id())
INTERVALO_CONTROL_MS = 1000    # Leer sensores y actualizar LEDs cada 1 segundo
INTERVALO_MQTT_MS    = 3000    # Publicar a MQTT cada 3 segundos

# Tópicos MQTT
TOPIC_PUB_DHT         = b"masaviva/sensor/dht"
TOPIC_PUB_TEMP        = b"masaviva/sensor/temp"
TOPIC_PUB_HUM         = b"masaviva/sensor/hum"
TOPIC_PUB_LUZ         = b"masaviva/sensor/luz"
TOPIC_PUB_TAPA        = b"masaviva/sensor/tapa"
TOPIC_PUB_CRECIMIENTO = b"masaviva/sensor/crecimiento"
TOPIC_PUB_ESTADO      = b"masaviva/estado"

TOPIC_SUB_RELE        = b"masaviva/control/rele"
TOPIC_SUB_BUZZER      = b"masaviva/control/buzzer"

# ==============================================================================
# 3. CONFIGURACIÓN DE PINES (HARDWARE MASAVIVA)
# ==============================================================================
ldr = ADC(Pin(34))
ldr.atten(ADC.ATTN_11DB)
ldr.width(ADC.WIDTH_12BIT)

led_verde    = Pin(14, Pin.OUT)  # D14 -> VERDE: Masa Lista (<= 10 cm)
led_amarillo = Pin(27, Pin.OUT)  # D27 -> AMARILLO: En fermentación / Calentando
led_rojo     = Pin(12, Pin.OUT)  # D12 -> ROJO: Alerta (Tapa abierta o Temp >= 28 °C)

RELE_ACTIVO_EN_BAJO = True
pin_rele = Pin(26, Pin.OUT)      # D26 -> IN1 del Relé

buzzer = PWM(Pin(25))            # D25 -> Buzzer
buzzer.duty(0)

sensor_dht = dht.DHT11(Pin(4, Pin.IN, Pin.PULL_UP))  # D4 -> DHT11

trig = Pin(5, Pin.OUT)           # D5  -> Trig HC-SR04
echo = Pin(18, Pin.IN)           # D18 -> Echo HC-SR04

# ==============================================================================
# 4. PARÁMETROS CALIBRADOS A TUS SENSORES
# ==============================================================================
TEMP_MIN = 26.0                # Debajo de 26 °C enciende calefactor (Relé ON)
TEMP_MAX = 28.0                # 28 °C o más dispara alerta ROJA de exceso de calor
UMBRAL_TAPA_LUZ = 62           # Con >= 62% de luz detecta TAPA ABIERTA (LED ROJO)
DISTANCIA_FRASCO_VACIO = 20.0  # cm cuando la masa está abajo (0%)
DISTANCIA_MASA_LISTA   = 10.0  # cm o menos cuando la masa ya subió (100% -> LED VERDE)

modo_rele = "AUTO"
calefactor_encendido = False
temp = 25
hum  = 50
ultimo_dht_ms = 0

total_registros = 0
temp_min_sesion = 99.0
temp_max_sesion = -99.0
crecimiento_max_sesion = 0
aperturas_tapa = 0
tapa_estaba_abierta = False


# ==============================================================================
# 5. FUNCIONES DE HARDWARE Y SENSORES
# ==============================================================================
def controlar_rele(encender):
    global calefactor_encendido
    calefactor_encendido = encender
    if RELE_ACTIVO_EN_BAJO:
        pin_rele.value(0 if encender else 1)
    else:
        pin_rele.value(1 if encender else 0)


def poner_leds(verde, amarillo, rojo):
    led_verde.value(1 if verde else 0)
    led_amarillo.value(1 if amarillo else 0)
    led_rojo.value(1 if rojo else 0)


def sonar_buzzer(frecuencia=1500, duracion_ms=120):
    buzzer.freq(frecuencia)
    buzzer.duty(512)
    time.sleep_ms(duracion_ms)
    buzzer.duty(0)


def leer_luz_ldr():
    lectura_raw = ldr.read()
    porcentaje_luz = int((4095 - lectura_raw) * 100 / 4095)
    return max(0, min(100, porcentaje_luz))


def medir_distancia_cm():
    try:
        trig.value(0)
        time.sleep_us(2)
        trig.value(1)
        time.sleep_us(10)
        trig.value(0)
        duracion = machine.time_pulse_us(echo, 1, 25000)
        if duracion < 0:
            return None
        return round((duracion * 0.0343) / 2.0, 1)
    except Exception:
        return None


def actualizar_dht11():
    global temp, hum, ultimo_dht_ms, temp_min_sesion, temp_max_sesion
    ahora = time.ticks_ms()
    if time.ticks_diff(ahora, ultimo_dht_ms) >= 2000:
        ultimo_dht_ms = ahora
        try:
            sensor_dht.measure()
            temp = sensor_dht.temperature()
            hum  = sensor_dht.humidity()
            if temp < temp_min_sesion:
                temp_min_sesion = temp
            if temp > temp_max_sesion:
                temp_max_sesion = temp
        except Exception:
            pass


def ejecutar_control_local():
    """
    Lógica clara de los 3 LEDs:
    - ROJO:     Tapa abierta (Luz >= 62%) o Exceso de temperatura (Temp >= 28 °C)
    - VERDE:    Masa lista para hornear (Distancia <= 10 cm, Crecimiento 100%)
    - AMARILLO: En proceso de fermentación (Distancia > 10 cm y Tapa cerrada)
    """
    global crecimiento_max_sesion, aperturas_tapa, tapa_estaba_abierta
    actualizar_dht11()
    luz_pct = leer_luz_ldr()
    distancia_cm = medir_distancia_cm()
    tapa_abierta = luz_pct >= UMBRAL_TAPA_LUZ

    if tapa_abierta and not tapa_estaba_abierta:
        aperturas_tapa += 1
    tapa_estaba_abierta = tapa_abierta

    if distancia_cm is not None:
        rango = DISTANCIA_FRASCO_VACIO - DISTANCIA_MASA_LISTA
        avance = DISTANCIA_FRASCO_VACIO - distancia_cm
        crecimiento_pct = int(max(0, min(100, (avance / rango) * 100)))
        if crecimiento_pct > crecimiento_max_sesion:
            crecimiento_max_sesion = crecimiento_pct
        masa_lista = distancia_cm <= DISTANCIA_MASA_LISTA
        str_crecimiento = f"{crecimiento_pct}% ({distancia_cm} cm)"
    else:
        crecimiento_pct = 0
        masa_lista = False
        str_crecimiento = "Sin lectura"

    # --- Selección de los 3 colores del semáforo ---
    if tapa_abierta:
        # 1. TAPA ABIERTA -> LED ROJO
        if modo_rele == "AUTO":
            controlar_rele(False)
        poner_leds(verde=False, amarillo=False, rojo=True)
        led_activo = "ROJO"
        sonar_buzzer(2000, 80)
        estado = "ALERTA: TAPA ABIERTA"

    elif temp >= TEMP_MAX:
        # 2. EXCESO DE TEMPERATURA (>= 28°C) -> LED ROJO
        if modo_rele == "AUTO":
            controlar_rele(False)
        poner_leds(verde=False, amarillo=False, rojo=True)
        led_activo = "ROJO"
        sonar_buzzer(2500, 120)
        estado = "EXCESO DE TEMP (>=28C)"

    elif masa_lista:
        # 3. MASA SUBIÓ AL 100% (<= 10 cm) -> LED VERDE
        if modo_rele == "AUTO":
            controlar_rele(False)
        poner_leds(verde=True, amarillo=False, rojo=False)
        led_activo = "VERDE"
        sonar_buzzer(1500, 120)
        estado = "MASA LISTA PARA HORNEAR (100%)"

    else:
        # 4. EN PROCESO DE FERMENTACIÓN (> 10 cm) -> LED AMARILLO
        if modo_rele == "AUTO":
            controlar_rele(temp < TEMP_MIN)
        poner_leds(verde=False, amarillo=True, rojo=False)
        led_activo = "AMARILLO"
        if temp < TEMP_MIN:
            estado = "FERMENTANDO - CALENTANDO (<26C)"
        else:
            estado = "FERMENTANDO EN PROCESO (26-27C)"

    return luz_pct, tapa_abierta, distancia_cm, crecimiento_pct, str_crecimiento, estado, led_activo


def obtener_fecha_hora():
    t = time.localtime(time.time() - 6 * 3600)
    return "{:04d}-{:02d}-{:02d} {:02d}:{:02d}:{:02d}".format(t[0], t[1], t[2], t[3], t[4], t[5])


# ==============================================================================
# 6. IMPLEMENTACIÓN COMPLETA DE FIREBASE (GUARDADO + ESTADÍSTICAS + CONTROL)
# ==============================================================================
def inicializar_control_firebase():
    try:
        gc.collect()
        url_ctrl = f"{FIREBASE_URL.rstrip('/')}/masaviva/control_remoto.json"
        cfg = {
            "modo_rele": modo_rele,
            "temp_min": TEMP_MIN,
            "temp_max": TEMP_MAX
        }
        res = urequests.put(url_ctrl, data=ujson.dumps(cfg))
        res.close()
        print("🔥 Firebase inicializado correctamente en:", FIREBASE_URL)
    except Exception as e:
        print("⚠️ Error inicializando Firebase:", e)
    finally:
        gc.collect()


def sincronizar_firebase(luz_pct, tapa_abierta, distancia_cm, crecimiento_pct, estado, led_activo):
    global total_registros, modo_rele, TEMP_MIN, TEMP_MAX
    gc.collect()
    base_url = FIREBASE_URL.rstrip("/")
    total_registros += 1
    fecha_actual = obtener_fecha_hora()

    registro = {
        "id_lectura": total_registros,
        "fecha_hora": fecha_actual,
        "temperatura_c": temp,
        "humedad_pct": hum,
        "luz_pct": luz_pct,
        "tapa": "ABIERTA" if tapa_abierta else "CERRADA",
        "distancia_cm": distancia_cm if distancia_cm is not None else -1,
        "crecimiento_pct": crecimiento_pct,
        "led_encendido": led_activo,
        "calefactor_rele": "ON" if calefactor_encendido else "OFF",
        "modo_rele": modo_rele,
        "estado": estado
    }

    resumen = {
        "ultima_actualizacion": fecha_actual,
        "total_registros_guardados": total_registros,
        "temp_actual_c": temp,
        "temp_minima_registrada_c": temp_min_sesion if temp_min_sesion != 99.0 else temp,
        "temp_maxima_registrada_c": temp_max_sesion if temp_max_sesion != -99.0 else temp,
        "crecimiento_maximo_pct": crecimiento_max_sesion,
        "veces_tapa_abierta": aperturas_tapa,
        "estado_actual": estado
    }

    try:
        r1 = urequests.put(f"{base_url}/masaviva/estado_actual.json", data=ujson.dumps(registro))
        r1.close()

        r2 = urequests.post(f"{base_url}/masaviva/historial.json", data=ujson.dumps(registro))
        r2.close()

        r3 = urequests.put(f"{base_url}/masaviva/resumen_sesion.json", data=ujson.dumps(resumen))
        r3.close()

        r4 = urequests.get(f"{base_url}/masaviva/control_remoto.json")
        if r4.status_code == 200:
            ctrl = r4.json()
            if isinstance(ctrl, dict):
                nuevo_modo = str(ctrl.get("modo_rele", modo_rele)).upper()
                if nuevo_modo in ["AUTO", "ON", "OFF"] and nuevo_modo != modo_rele:
                    modo_rele = nuevo_modo
                    if modo_rele == "ON":
                        controlar_rele(True)
                    elif modo_rele == "OFF":
                        controlar_rele(False)
                    print(f"🔥 Modo Relé actualizado desde Firebase -> {modo_rele}")
                TEMP_MIN = float(ctrl.get("temp_min", TEMP_MIN))
                TEMP_MAX = float(ctrl.get("temp_max", TEMP_MAX))
        r4.close()

        print(f"🔥 Firebase OK (#{total_registros}) -> [{fecha_actual}] Temp:{temp}C | LED:{led_activo} | Masa:{crecimiento_pct}%")
    except Exception as e:
        print("⚠️ Error al guardar en Firebase:", e)
    finally:
        gc.collect()


# ==============================================================================
# 7. CONEXIÓN WI-FI Y MQTT
# ==============================================================================
def conectar_wifi():
    wlan = network.WLAN(network.STA_IF)
    wlan.active(True)
    if not wlan.isconnected():
        print(f"Conectando a Wi-Fi '{WIFI_SSID}' (máx 8s)...", end="")
        wlan.connect(WIFI_SSID, WIFI_PASS)
        intentos = 0
        while not wlan.isconnected() and intentos < 16:
            print(".", end="")
            time.sleep(0.5)
            intentos += 1
    if wlan.isconnected():
        print("\n✅ Wi-Fi Conectado! IP:", wlan.ifconfig()[0])
        try:
            ntptime.settime()
        except Exception:
            pass
        return True
    else:
        print("\n⚠️ Sin Wi-Fi por ahora. Funcionando en MODO LOCAL (LEDs y sensores activos).")
        return False


def al_recibir_mqtt(topico, mensaje):
    global modo_rele
    msg = mensaje.decode("utf-8").strip().upper()
    print(f"📩 Comando celular -> {topico.decode()}: {msg}")

    if topico == TOPIC_SUB_RELE:
        if msg in ["ON", "1"]:
            modo_rele = "ON"
            controlar_rele(True)
        elif msg in ["OFF", "0"]:
            modo_rele = "OFF"
            controlar_rele(False)
        else:
            modo_rele = "AUTO"

    elif topico == TOPIC_SUB_BUZZER:
        if msg in ["ON", "1"]:
            sonar_buzzer(1800, 300)
        else:
            buzzer.duty(0)


def conectar_mqtt():
    wlan = network.WLAN(network.STA_IF)
    if not wlan.isconnected():
        return None
    client = MQTTClient(CLIENT_ID, MQTT_BROKER, port=MQTT_PORT, keepalive=60)
    client.set_callback(al_recibir_mqtt)
    client.connect()
    client.subscribe(TOPIC_SUB_RELE)
    client.subscribe(TOPIC_SUB_BUZZER)
    print("✅ Conectado al bróker MQTT!")
    return client


# ==============================================================================
# 8. PROGRAMA PRINCIPAL
# ==============================================================================
def main():
    controlar_rele(False)
    poner_leds(True, False, False)
    time.sleep(0.3)
    poner_leds(False, True, False)
    time.sleep(0.3)
    poner_leds(False, False, True)
    sonar_buzzer(1800, 120)
    time.sleep(0.3)

    luz_pct, tapa_abierta, distancia_cm, crecimiento_pct, str_crecimiento, estado, led_activo = ejecutar_control_local()

    if conectar_wifi():
        inicializar_control_firebase()
        sincronizar_firebase(luz_pct, tapa_abierta, distancia_cm, crecimiento_pct, estado, led_activo)

    client = None
    try:
        client = conectar_mqtt()
    except Exception as e:
        print("⚠️ MQTT en espera:", e)

    ultimo_control_ms  = time.ticks_ms()
    ultimo_mqtt_ms     = time.ticks_ms()
    ultimo_firebase_ms = time.ticks_ms()

    print("\n🚀 MasaViva en ejecución (LEDs cada 1s | MQTT cada 3s | Firebase cada 10s)...\n")

    while True:
        ahora = time.ticks_ms()

        if time.ticks_diff(ahora, ultimo_control_ms) >= INTERVALO_CONTROL_MS:
            ultimo_control_ms = ahora
            luz_pct, tapa_abierta, distancia_cm, crecimiento_pct, str_crecimiento, estado, led_activo = ejecutar_control_local()
            str_tapa = "ABIERTA" if tapa_abierta else "CERRADA"
            str_dht  = f"{temp} C | {hum} %"
            print(f"💡 LED: {led_activo} | Temp/Hum: {str_dht} | Luz: {luz_pct}% ({str_tapa}) | Masa: {str_crecimiento} | {estado}")

            if time.ticks_diff(ahora, ultimo_mqtt_ms) >= INTERVALO_MQTT_MS:
                ultimo_mqtt_ms = ahora
                if client:
                    try:
                        client.check_msg()
                        client.publish(TOPIC_PUB_DHT, str_dht)
                        client.publish(TOPIC_PUB_TEMP, str(temp))
                        client.publish(TOPIC_PUB_HUM, str(hum))
                        client.publish(TOPIC_PUB_LUZ, f"{luz_pct}%")
                        client.publish(TOPIC_PUB_TAPA, str_tapa)
                        client.publish(TOPIC_PUB_CRECIMIENTO, str_crecimiento)
                        client.publish(TOPIC_PUB_ESTADO, estado)
                    except Exception:
                        client = None

            if time.ticks_diff(ahora, ultimo_firebase_ms) >= INTERVALO_FIREBASE_MS:
                ultimo_firebase_ms = ahora
                if network.WLAN(network.STA_IF).isconnected():
                    sincronizar_firebase(luz_pct, tapa_abierta, distancia_cm, crecimiento_pct, estado, led_activo)

        time.sleep_ms(50)


main()