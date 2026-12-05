import machine
from machine import Pin, ADC, PWM
import network
import dht
import time
import ubinascii
import ujson
try:
    import urequests                 # nombre viejo de la librería
except ImportError:
    import requests as urequests     # en MicroPython nuevo se llama "requests"
import ntptime
import gc
from umqtt.simple import MQTTClient

# ==============================================================================
# 1. DESACTIVAR DETECTOR DE BROWNOUT (Evita reinicios con Wi-Fi + Relé)
# ==============================================================================
machine.mem32[0x3FF480D4] = 0

# ==============================================================================
# 2. CONFIGURACIÓN DE WI-FI, MQTT Y FIREBASE
# ==============================================================================
WIFI_SSID = "Tronko House"
WIFI_PASS = "ChrisTadeo1#"

# --- Configuración de Firebase Realtime Database ---
# rstrip quita la diagonal del final para que no quede "//masaviva" en la URL
FIREBASE_URL = "https://masaviva-default-rtdb.firebaseio.com/".rstrip("/")
INTERVALO_FIREBASE_MS = 15000  # Guardar en Firebase cada 15 segundos

# --- Configuración de Bróker MQTT ---
MQTT_BROKER = "test.mosquitto.org"
MQTT_PORT   = 1883
CLIENT_ID   = b"masaviva_" + ubinascii.hexlify(machine.unique_id())
INTERVALO_MQTT_MS = 3000       # Publicar a MQTT cada 3 segundos

# Tópicos donde el ESP32 PUBLICA hacia el celular
TOPIC_PUB_DHT         = b"masaviva/sensor/dht"
TOPIC_PUB_TEMP        = b"masaviva/sensor/temp"
TOPIC_PUB_HUM         = b"masaviva/sensor/hum"
TOPIC_PUB_LUZ         = b"masaviva/sensor/luz"
TOPIC_PUB_TAPA        = b"masaviva/sensor/tapa"
TOPIC_PUB_CRECIMIENTO = b"masaviva/sensor/crecimiento"
TOPIC_PUB_ESTADO      = b"masaviva/estado"
TOPIC_PUB_RELE        = b"masaviva/sensor/rele"   # Para que la web vea si el calefactor está ON/OFF
TOPIC_PUB_FOCO        = b"masaviva/sensor/foco"   # Estado del foco: "ON (175 s)" u "OFF"
TOPIC_PUB_CAM_TOMAR   = b"masaviva/camara/tomar"  # Para pedirle una foto a la ESP32-CAM

# Tópicos que el ESP32 ESCUCHA desde el celular (Switches)
TOPIC_SUB_RELE        = b"masaviva/control/rele"
TOPIC_SUB_BUZZER      = b"masaviva/control/buzzer"
TOPIC_SUB_FOCO        = b"masaviva/control/foco"  # ON / OFF -> modo observación

# ==============================================================================
# 3. CONFIGURACIÓN DE PINES (HARDWARE MASAVIVA)
# ==============================================================================
ldr = ADC(Pin(34))               # D34 -> AO del módulo LDR
ldr.atten(ADC.ATTN_11DB)
ldr.width(ADC.WIDTH_12BIT)

led_verde    = Pin(14, Pin.OUT, value=0)  # D14 -> Óptimo (24-28 °C)
led_amarillo = Pin(27, Pin.OUT, value=0)  # D27 -> Calentando (< 24 °C)
led_rojo     = Pin(12, Pin.OUT, value=0)  # D12 -> Alerta (> 28 °C o Tapa abierta)

RELE_ACTIVO_EN_BAJO = True
pin_rele = Pin(26, Pin.OUT, value=1)      # D26 -> IN del Relé (arranca APAGADO)

# Foco para la cámara (otro canal del relé). Si el foco prende solo al arrancar
# y se apaga cuando le pides que prenda, cambia esto a False.
FOCO_ACTIVO_EN_BAJO = True
pin_foco = Pin(33, Pin.OUT, value=1 if FOCO_ACTIVO_EN_BAJO else 0)  # D33 -> IN del Relé del foco (arranca APAGADO)

buzzer = PWM(Pin(25))            # D25 -> Buzzer
buzzer.duty(0)

sensor_dht = dht.DHT11(Pin(4, Pin.IN, Pin.PULL_UP))  # D4 -> DHT11

trig = Pin(5, Pin.OUT, value=0)  # D5  -> Trig HC-SR04
echo = Pin(18, Pin.IN)           # D18 -> Echo HC-SR04

# ==============================================================================
# 4. PARÁMETROS DE FERMENTACIÓN Y VARIABLES DE CONTROL
# ==============================================================================
TEMP_MIN = 24.0       # Abajo de esto prende el calefactor
TEMP_MAX = 28.0       # Arriba de esto es exceso de temperatura
TEMP_APAGAR = 26.0    # Histéresis: ya prendido, sigue calentando hasta llegar a 26 °C
UMBRAL_TAPA_LUZ = 75
DISTANCIA_FRASCO_VACIO = 16.0
DISTANCIA_MASA_LISTA   = 8.0

modo_rele = "AUTO"
calefactor_encendido = False

# --- Modo observación (foco prendido para la cámara) ---
# Mientras el foco está prendido, el LDR NO se usa para detectar la tapa,
# porque la luz del foco haría creer que la tapa está abierta.
DURACION_OBSERVACION_MS = 3 * 60 * 1000  # El foco se apaga solo a los 3 minutos
ESPERA_FOTO_MS = 1500                    # Esperar a que el foco ilumine antes de pedir la foto
GRACIA_LDR_MS  = 2000                    # Al apagar el foco, seguir ignorando la tapa 2 s más

modo_observacion   = False
inicio_observacion = 0
gracia_activa      = False
inicio_gracia      = 0
foto_pendiente     = False   # pedir foto a la cámara cuando el foco ya alumbre
foco_cambio        = False   # avisar a la web en cuanto cambie el foco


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


def controlar_foco(encender):
    if FOCO_ACTIVO_EN_BAJO:
        pin_foco.value(0 if encender else 1)
    else:
        pin_foco.value(1 if encender else 0)


def activar_observacion(activar):
    """Prende/apaga el foco y el modo observación (la tapa deja de revisarse)."""
    global modo_observacion, inicio_observacion, gracia_activa, inicio_gracia
    global foto_pendiente, foco_cambio
    if activar:
        modo_observacion = True
        inicio_observacion = time.ticks_ms()   # si ya estaba prendido, reinicia los 3 min
        foto_pendiente = True
        print("💡 Modo observación ON: foco prendido, tapa ignorada")
    else:
        if modo_observacion:
            # La luz no se va al instante: unos segundos más sin revisar la tapa
            gracia_activa = True
            inicio_gracia = time.ticks_ms()
            print("💡 Modo observación OFF: foco apagado")
        modo_observacion = False
        foto_pendiente = False
    controlar_foco(modo_observacion)
    foco_cambio = True


def tapa_ignorada():
    """True si ahorita NO se debe usar el LDR para saber si la tapa está abierta."""
    global gracia_activa
    if modo_observacion:
        return True
    if gracia_activa:
        if time.ticks_diff(time.ticks_ms(), inicio_gracia) < GRACIA_LDR_MS:
            return True
        gracia_activa = False
    return False


def texto_foco():
    """Lo que se manda a la web: "ON (175 s)" con los segundos que faltan, u "OFF"."""
    if modo_observacion:
        pasado = time.ticks_diff(time.ticks_ms(), inicio_observacion)
        restante = max(0, (DURACION_OBSERVACION_MS - pasado) // 1000)
        return "ON ({} s)".format(restante)
    return "OFF"


def poner_leds(verde, amarillo, rojo):
    led_verde.value(1 if verde else 0)
    led_amarillo.value(1 if amarillo else 0)
    led_rojo.value(1 if rojo else 0)


def sonar_buzzer(frecuencia=1500, duracion_ms=150):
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
        duracion = machine.time_pulse_us(echo, 1, 30000)
        if duracion < 0:
            return None
        return round((duracion * 0.0343) / 2.0, 1)
    except Exception:
        return None


def leer_dht11():
    try:
        sensor_dht.measure()
        return sensor_dht.temperature(), sensor_dht.humidity()
    except Exception:
        return None, None


def obtener_fecha_hora():
    """Devuelve la fecha y hora local (UTC-6 México) en formato YYYY-MM-DD HH:MM:SS."""
    t = time.localtime(time.time() - 6 * 3600)
    return "{:04d}-{:02d}-{:02d} {:02d}:{:02d}:{:02d}".format(t[0], t[1], t[2], t[3], t[4], t[5])


# ==============================================================================
# 6. ENVÍO DE REGISTROS A FIREBASE REALTIME DATABASE
# ==============================================================================
def guardar_en_firebase(temp, hum, luz_pct, tapa_abierta, distancia_cm, crecimiento_pct, estado):
    if "TU-PROYECTO" in FIREBASE_URL:
        print("ℹ️ Firebase pendiente: pon tu link en FIREBASE_URL para guardar en la nube.")
        return

    gc.collect()  # Limpiar memoria RAM antes de abrir conexión HTTPS
    registro = {
        "fecha_hora": obtener_fecha_hora(),
        "temperatura_c": temp if temp is not None else -1,
        "humedad_pct": hum if hum is not None else -1,
        "luz_pct": luz_pct,
        "tapa": "MODO OBSERVACION" if modo_observacion else ("ABIERTA" if tapa_abierta else "CERRADA"),
        "foco": "ON" if modo_observacion else "OFF",
        "distancia_cm": distancia_cm if distancia_cm is not None else -1,
        "crecimiento_pct": crecimiento_pct,
        "calefactor_rele": "ON" if calefactor_encendido else "OFF",
        "modo_rele": modo_rele,
        "estado": estado
    }
    datos_json = ujson.dumps(registro)

    try:
        # 1. Actualizar el estado actual en vivo (PUT sobrescribe el nodo)
        url_actual = FIREBASE_URL + "/masaviva/estado_actual.json"
        res1 = urequests.put(url_actual, data=datos_json)
        res1.close()

        # 2. Agregar un registro nuevo al historial (POST crea un ID único)
        url_historial = FIREBASE_URL + "/masaviva/historial.json"
        res2 = urequests.post(url_historial, data=datos_json)
        res2.close()

        print(f"🔥 Guardado en Firebase -> [{registro['fecha_hora']}] Temp:{temp}C | Masa:{crecimiento_pct}%")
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
        print(f"Conectando a Wi-Fi '{WIFI_SSID}'...", end="")
        # Si un código anterior se quedó a medias conectándose, se corta ese intento
        # (si no, sale "OSError: Wifi Internal State Error")
        try:
            wlan.disconnect()
        except Exception:
            pass
        time.sleep(0.3)
        try:
            wlan.connect(WIFI_SSID, WIFI_PASS)
        except OSError:
            # Último recurso: apagar y prender el Wi-Fi del ESP32 y volver a intentar
            wlan.active(False)
            time.sleep(1)
            wlan.active(True)
            wlan.connect(WIFI_SSID, WIFI_PASS)
        intentos = 0
        while not wlan.isconnected() and intentos < 30:
            print(".", end="")
            time.sleep(0.5)
            intentos += 1
    if wlan.isconnected():
        print("\n✅ Wi-Fi Conectado! IP:", wlan.ifconfig()[0])
        try:
            ntptime.settime()  # Sincronizar reloj por internet para Firebase
            print("🕒 Hora sincronizada por internet:", obtener_fecha_hora())
        except Exception:
            print("⚠️ No se pudo sincronizar la hora NTP, usando reloj interno.")
        return True
    else:
        print("\n❌ No se pudo conectar al Wi-Fi. Revisa SSID y contraseña.")
        return False


def al_recibir_mqtt(topico, mensaje):
    global modo_rele
    msg = mensaje.decode("utf-8").strip().upper()
    print(f"📩 Comando desde celular -> Tópico: {topico.decode()} | Mensaje: {msg}")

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

    elif topico == TOPIC_SUB_FOCO:
        if msg in ["ON", "1"]:
            activar_observacion(True)
        elif msg in ["OFF", "0"]:
            activar_observacion(False)


def conectar_mqtt():
    client = MQTTClient(CLIENT_ID, MQTT_BROKER, port=MQTT_PORT, keepalive=60)
    client.set_callback(al_recibir_mqtt)
    client.connect()
    client.subscribe(TOPIC_SUB_RELE)
    client.subscribe(TOPIC_SUB_BUZZER)
    client.subscribe(TOPIC_SUB_FOCO)
    print("✅ Conectado al bróker MQTT y suscrito a controles del celular!")
    return client


# ==============================================================================
# 8. PROGRAMA PRINCIPAL
# ==============================================================================
def main():
    global foto_pendiente, foco_cambio

    # Autoprueba rápida de inicio
    controlar_rele(False)
    controlar_foco(False)
    poner_leds(True, False, False)
    time.sleep(0.3)
    poner_leds(False, True, False)
    time.sleep(0.3)
    poner_leds(False, False, True)
    sonar_buzzer(1800, 120)
    time.sleep(0.3)
    poner_leds(False, False, False)

    conectar_wifi()

    client = None
    try:
        client = conectar_mqtt()
    except Exception as e:
        print("⚠️ Error conectando a MQTT:", e)

    ultimo_envio_mqtt     = time.ticks_ms()
    ultimo_envio_firebase = time.ticks_ms()
    temp, hum = None, None   # None hasta que el DHT11 dé su primera lectura

    print("\n🚀 MasaViva en ejecución (MQTT cada 3s | Firebase cada 15s)...\n")

    while True:
        try:
            # 1. Revisar comandos del celular sin bloquear
            if client:
                client.check_msg()

            ahora = time.ticks_ms()

            # 1b. Modo observación: apagado automático, foto con foco y aviso a la web
            if modo_observacion and time.ticks_diff(ahora, inicio_observacion) >= DURACION_OBSERVACION_MS:
                print("⏱️ Se cumplió el tiempo del modo observación")
                activar_observacion(False)

            if foto_pendiente and time.ticks_diff(ahora, inicio_observacion) >= ESPERA_FOTO_MS:
                foto_pendiente = False
                if client:
                    client.publish(TOPIC_PUB_CAM_TOMAR, b"foto")
                    print("📷 Foto pedida a la cámara con el foco prendido")

            if foco_cambio:
                foco_cambio = False
                if client:
                    client.publish(TOPIC_PUB_FOCO, texto_foco())

            # 2. Cada 3 segundos: leer sensores, controlar incubadora y enviar a MQTT
            if time.ticks_diff(ahora, ultimo_envio_mqtt) >= INTERVALO_MQTT_MS:
                ultimo_envio_mqtt = ahora

                luz_pct = leer_luz_ldr()
                t_leida, h_leida = leer_dht11()
                if t_leida is not None:
                    temp, hum = t_leida, h_leida

                distancia_cm = medir_distancia_cm()
                # Con el foco prendido el LDR no sirve para la tapa, así que se ignora
                ignorar_tapa = tapa_ignorada()
                tapa_abierta = (luz_pct >= UMBRAL_TAPA_LUZ) and not ignorar_tapa

                if distancia_cm is not None:
                    rango = DISTANCIA_FRASCO_VACIO - DISTANCIA_MASA_LISTA
                    avance = DISTANCIA_FRASCO_VACIO - distancia_cm
                    crecimiento_pct = int(max(0, min(100, (avance / rango) * 100)))
                    masa_lista = distancia_cm <= DISTANCIA_MASA_LISTA
                    str_crecimiento = f"{crecimiento_pct}% ({distancia_cm} cm)"
                else:
                    crecimiento_pct = 0
                    masa_lista = False
                    str_crecimiento = "Sin lectura"

                # Lógica de control
                if temp is None:
                    # Seguridad: sin lectura del DHT11 NO se prende la plancha
                    # (aunque la hayan puesto en ON desde el celular o la web)
                    controlar_rele(False)
                    poner_leds(False, False, True)
                    estado = "SIN LECTURA DHT11"
                elif tapa_abierta:
                    if modo_rele == "AUTO":
                        controlar_rele(False)
                    poner_leds(False, False, True)
                    sonar_buzzer(2000, 80)
                    estado = "ALERTA: TAPA ABIERTA"
                elif masa_lista:
                    if modo_rele == "AUTO":
                        controlar_rele(False)
                    poner_leds(True, False, False)
                    sonar_buzzer(1500, 150)
                    estado = "MASA LISTA PARA HORNEAR"
                elif temp < TEMP_MIN:
                    if modo_rele == "AUTO":
                        controlar_rele(True)
                    poner_leds(False, True, False)
                    estado = "CALENTANDO (<24C)"
                elif TEMP_MIN <= temp <= TEMP_MAX:
                    if modo_rele == "AUTO":
                        # Histéresis: si ya venía calentando, sigue hasta TEMP_APAGAR
                        # (evita que el relé prenda y apague cada 3 seg)
                        controlar_rele(calefactor_encendido and temp < TEMP_APAGAR)
                    poner_leds(True, False, False)
                    estado = "FERMENTACION OPTIMA (24-28C)"
                else:
                    # Seguridad: con exceso de temperatura se apaga SIEMPRE,
                    # aunque esté en modo ON (es una plancha, no se puede quedar prendida)
                    controlar_rele(False)
                    poner_leds(False, False, True)
                    sonar_buzzer(2500, 150)
                    estado = "EXCESO DE TEMP (>28C)"

                if ignorar_tapa:
                    str_tapa = "MODO OBSERVACION"
                else:
                    str_tapa = "ABIERTA" if tapa_abierta else "CERRADA"
                str_dht  = f"{temp} C | {hum} %"

                print(f"📡 MQTT -> Temp/Hum: {str_dht} | Luz: {luz_pct}% ({str_tapa}) | Masa: {str_crecimiento} | Relé: {'ON' if calefactor_encendido else 'OFF'} | Foco: {texto_foco()} | {estado}")

                if client:
                    client.publish(TOPIC_PUB_DHT, str_dht)
                    client.publish(TOPIC_PUB_TEMP, str(temp))
                    client.publish(TOPIC_PUB_HUM, str(hum))
                    client.publish(TOPIC_PUB_LUZ, f"{luz_pct}%")
                    client.publish(TOPIC_PUB_TAPA, str_tapa)
                    client.publish(TOPIC_PUB_CRECIMIENTO, str_crecimiento)
                    client.publish(TOPIC_PUB_ESTADO, estado)
                    client.publish(TOPIC_PUB_RELE, f"{'ON' if calefactor_encendido else 'OFF'} ({modo_rele})")
                    client.publish(TOPIC_PUB_FOCO, texto_foco())

                # 3. Cada 15 segundos: guardar registro en Firebase
                if time.ticks_diff(ahora, ultimo_envio_firebase) >= INTERVALO_FIREBASE_MS:
                    ultimo_envio_firebase = ahora
                    guardar_en_firebase(
                        temp, hum, luz_pct, tapa_abierta, distancia_cm, crecimiento_pct, estado
                    )

            time.sleep_ms(50)

        except Exception as e:
            print("⚠️ Reconectando...", e)
            time.sleep(2)
            try:
                conectar_wifi()   # por si se cayó el Wi-Fi del celular
                client = conectar_mqtt()
            except Exception:
                pass


main()
