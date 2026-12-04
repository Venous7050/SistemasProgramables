# MEOWGUARD — Sistemas Programables
# Integrantes: Mónica Moreno Torres (23241119) y Leonardo Gael Niño Cabrera (23240382)
# Archivo: main.py
# Objetivo: Inicializar hardware, leer sensores y atender el control web, MQTT y Firebase.

"""MEOWGUARD: frontal ultrasound, battery, web and local MQTT control."""
import network
import uasyncio as asyncio
import time
import json
from machine import Pin, PWM, ADC, time_pulse_us
import battery as battery_config
import mqtt_config
import firebase_config
from navigation import Navigator, FrontFilter, decode_front_pulse, FRONT_STOP_CM
from control import Control
from mqtt_control import LocalMQTT
from firebase_sync import FirebaseBridge
from wifi_connection import get_station_connection, start_access_point

SSID = 'MEOWGUARD'
PASSWORD = 'CAMBIA_ESTA_CONTRASENA_8_CHARS'
SENSOR_STALE_MS = 350
# Four inputs of the same H-bridge, in the existing control order.
MOTOR_GPIO_1 = 13
MOTOR_GPIO_2 = 33
MOTOR_GPIO_3 = 27
MOTOR_GPIO_4 = 32
motor_pins = [Pin(n, Pin.OUT, value=0) for n in
              (MOTOR_GPIO_1, MOTOR_GPIO_2, MOTOR_GPIO_3, MOTOR_GPIO_4)]
motor_pwm = []
PATTERNS = {'s': (0, 0, 0, 0), 'f': (1, 0, 1, 0), 'b': (0, 1, 0, 1),
            'l': (0, 1, 1, 0), 'r': (1, 0, 0, 1)}
last_motion = 's'
last_motion_change = time.ticks_ms()
last_output = ('s', 0, 0)
trig = Pin(25, Pin.OUT, value=0)
echo = Pin(26, Pin.IN)
nav = Navigator(time.ticks_diff)
front_filter = FrontFilter()
control = Control(time.ticks_diff)
front_cm = None
front_raw = None
front_control_cm = None
front_state = 'waiting'
front_ok = False
last_front = None
sensor_error = None
controller_error = None
control_reason = 'Detenido'
motion_reason = 'Detenido'
battery_voltage = None
battery_percent = None
battery_state = 'disabled' if not battery_config.ENABLED else 'waiting'
battery_error = None
battery_last_read = None
mqtt_clients = 0
mqtt_state = 'starting' if mqtt_config.ENABLED else 'disabled'
firebase_info = {'state': 'starting' if firebase_config.FIREBASE_ENABLED else 'disabled', 'error': None}
firebase_bridge = FirebaseBridge(firebase_config, FRONT_STOP_CM)


def set_duty(channel, percent):
    percent = max(0, min(100, int(percent)))
    if hasattr(channel, 'duty_u16'):
        channel.duty_u16(percent * 65535 // 100)
    else:
        channel.duty(percent * 1023 // 100)


def drive(direction, left=0, right=0):
    global last_motion, last_output, last_motion_change
    output = (direction, left, right) if direction != 's' else ('s', 0, 0)
    if direction != 's' and output == last_output:
        return
    if direction != last_motion:
        last_motion_change = time.ticks_ms()
        for channel in motor_pwm:
            set_duty(channel, 0)
        time.sleep_ms(3)
    for index, (channel, enabled) in enumerate(zip(motor_pwm, PATTERNS[direction])):
        set_duty(channel, (left if index < 2 else right) if enabled else 0)
    last_motion, last_output = direction, output


def apply_command(cmd, power=None, source='web'):
    global controller_error, control_reason
    reset = control.apply(cmd, time.ticks_ms(), source, power)
    if reset or cmd in ('stop', 's', 'manual') or control.power == 0:
        drive('s')
        nav.reset()
        controller_error = None
    control_reason = 'Control ' + source


def mqtt_connection(count, disconnected):
    global mqtt_clients, control_reason
    mqtt_clients = count
    if disconnected and control.source == 'mqtt':
        control.stop()
        drive('s')
        control_reason = 'Cliente MQTT desconectado'


def front_ready(now):
    return front_ok and last_front is not None and time.ticks_diff(now, last_front) < SENSOR_STALE_MS


def battery_status(now):
    state, voltage, percent = battery_state, battery_voltage, battery_percent
    if battery_last_read is not None and time.ticks_diff(now, battery_last_read) >= 2000:
        state, voltage, percent = 'stale', None, None
    if last_motion != 's' or time.ticks_diff(now, last_motion_change) < battery_config.REST_MS:
        percent = None
        if state == 'ready':
            state = 'under_load'
    return {'state': state, 'voltage': voltage, 'percent': percent, 'error': battery_error}


def status_data():
    now = time.ticks_ms()
    pattern = PATTERNS[last_motion]
    pins = (MOTOR_GPIO_1, MOTOR_GPIO_2, MOTOR_GPIO_3, MOTOR_GPIO_4)
    gpio_pwm = {str(pin): (last_output[1] if index < 2 else last_output[2]) if pattern[index] else 0
                for index, pin in enumerate(pins)}
    return {'mode': control.mode, 'source': control.source, 'power': control.power,
            'front': front_cm, 'raw_front': front_raw, 'front_state': front_state,
            'assumed_clear': front_filter.assumed_clear, 'ready': front_ready(now),
            'state': nav.state if control.mode == 'auto' else 'manual',
            'reason': motion_reason, 'requested_command': control.command,
            'gpio_pwm_requested': gpio_pwm,
            'motion': last_motion, 'left_speed': last_output[1], 'right_speed': last_output[2],
            'turn_direction': nav.direction, 'turn_steps': nav.steps, 'turn_locked': nav.escape_turn,
            'recovery_stage': nav.recovery_stage,
            'reverse_already_used': nav.reverse_used,
            'front_limit_cm': nav.active_stop_cm() if control.mode == 'auto' else None,
            'battery': battery_status(now), 'mqtt': mqtt_state, 'mqtt_clients': mqtt_clients,
            'firebase': firebase_info,
            'error': controller_error or nav.fault or sensor_error}


async def firebase_loop():
    global firebase_info, control_reason
    if not firebase_config.FIREBASE_ENABLED:
        return
    if not firebase_config.WIFI_SSID or firebase_config.WIFI_SSID == 'NOMBRE_DE_TU_RED_WIFI':
        firebase_info = {'state': 'needs_wifi', 'error': 'Configurar WIFI_SSID y WIFI_PASSWORD al principio del archivo'}
        return
    connection = get_station_connection(network, firebase_config)
    last_worker_attempt = None
    while True:
        try:
            now = time.ticks_ms()
            wifi_info = connection.poll(now)
            connected = wifi_info['connected']
            firebase_bridge.update(connected, status_data())
            if connected and (last_worker_attempt is None or time.ticks_diff(now, last_worker_attempt) >= 15000):
                last_worker_attempt = now
                firebase_bridge.start()  # Reserve the thread stack only after WiFi connects.
            info, pending = firebase_bridge.poll()
            firebase_info = info if connected else wifi_info
            if connected:
                firebase_info = dict(firebase_info)
                firebase_info['station_ip'] = wifi_info['station_ip']
            if firebase_info['state'] != 'connected':
                if control.source == 'firebase':
                    control.stop()
                    drive('s')
                    control_reason = 'Firebase no disponible: control detenido'
            elif pending is not None:
                (cmd, power), received = pending
                age = time.ticks_diff(now, received)
                if cmd in ('stop', 'manual') or 0 <= age <= 650:
                    apply_command(cmd, power, 'firebase')
        except Exception as exc:
            firebase_info = {'state': 'error', 'error': str(exc)}
            if control.source == 'firebase':
                control.stop()
                drive('s')
                control_reason = 'Error Firebase: control detenido'
        await asyncio.sleep_ms(100)


async def battery_loop():
    global battery_voltage, battery_percent, battery_state, battery_error, battery_last_read
    if not battery_config.ENABLED:
        return
    try:
        adc = ADC(Pin(battery_config.GPIO))
        adc.atten(ADC.ATTN_11DB)
        if not hasattr(adc, 'read_uv'):
            raise ValueError('Actualizar MicroPython: se requiere ADC.read_uv')
    except Exception as exc:
        battery_state, battery_error = 'error', str(exc)
        return
    while True:
        try:
            readings = sorted(adc.read_uv() for _ in range(9))
            battery_voltage = battery_config.voltage_from_uv(readings[4])
            now = time.ticks_ms()
            rested = last_motion == 's' and time.ticks_diff(now, last_motion_change) >= battery_config.REST_MS
            battery_percent = battery_config.voltage_level_percent(battery_voltage) if rested else None
            battery_state = 'ready' if rested else 'under_load'
            battery_error, battery_last_read = None, now
        except Exception as exc:
            battery_voltage, battery_percent = None, None
            battery_state, battery_error = 'error', str(exc)
        await asyncio.sleep_ms(500)


def measure_cm():
    trig.off()
    time.sleep_us(3)
    trig.on()
    time.sleep_us(10)
    trig.off()
    return decode_front_pulse(time_pulse_us(echo, 1, 25000))


async def sensor_loop():
    global front_cm, front_raw, front_control_cm, front_state, front_ok, last_front, sensor_error
    while True:
        try:
            front_raw, front_state = measure_cm()
            no_echo = front_state in ('no_echo', 'out_of_range')
            front_control_cm = front_filter.update(front_raw, no_echo=no_echo)
            front_cm = None if no_echo else front_control_cm
            front_ok = (front_control_cm is not None or front_filter.assumed_clear) and front_filter.good >= 3
            sensor_error = 'Pulso frontal invalido' if front_state == 'invalid' else None
        except Exception as exc:
            front_raw = None
            front_cm = front_filter.update(None)
            front_control_cm, front_state, front_ok = None, 'error', False
            sensor_error = repr(exc)
        last_front = time.ticks_ms()
        await asyncio.sleep_ms(80)


async def movement_loop():
    global controller_error, control_reason, motion_reason
    while True:
        try:
            now = time.ticks_ms()
            if control.expired(now):
                control.stop()
                drive('s')
                control_reason = 'Orden manual vencida'
            valid = front_ready(now)
            if control.mode == 'manual':
                desired = control.command
                motion_reason = control_reason if desired == 's' else 'Control manual: ultrasonico solo informativo'
                speed = control.power
                drive(desired, speed, speed)
            else:
                direction, left, right = nav.step(now, front_control_cm, valid, front_filter.assumed_clear)
                drive(direction, control.scale(left), control.scale(right))
                motion_reason = nav.reason
        except Exception as exc:
            controller_error = repr(exc)
            motion_reason = 'Control detenido por error'
            control.stop()
            drive('s')
            print('Control detenido:', controller_error)
        await asyncio.sleep_ms(25)


PAGE = '''<!doctype html><html lang="es"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1"><title>MEOWGUARD</title>
<style>*{-webkit-user-select:none;user-select:none;-webkit-touch-callout:none;-webkit-user-drag:none}body{font-family:system-ui;background:#101820;color:white;text-align:center;margin:20px}button{padding:17px;margin:5px;border:0;border-radius:12px;font-size:17px;min-width:85px;touch-action:none}#stop{background:#e74c3c;color:white;width:260px}.mode{background:#3498db;color:white}#status{white-space:pre-line;margin:20px auto;padding:15px;background:#203040;border-radius:12px;max-width:420px}.power{max-width:360px;margin:18px auto;padding:15px;background:#203040;border-radius:12px}input[type=range]{display:block;width:100%;min-height:44px;touch-action:none;accent-color:#49c5b6}</style>
</head><body><h1>MEOWGUARD</h1><div id="battery" role="status">Batería: consultando...</div><div id="firebase" role="status">Firebase: consultando...</div><div id="status">Conectando...</div>
<div class="power"><label for="power">Potencia: <output id="powerValue">55%</output></label><input id="power" type="range" min="0" max="100" step="1" value="55" aria-label="Potencia de las llantas"><small>0 detiene. Empieza con potencia moderada.</small></div>
<button class="mode" data-mode="auto">Automático</button><button class="mode" data-mode="manual">Manual</button>
<div><button data-dir="f">▲</button></div><div><button data-dir="l">◀</button><button data-dir="b">▼</button><button data-dir="r">▶</button></div>
<button id="stop">■ PARADA</button><p>Mantén pulsado para conducir. Suelta para detener.</p>
<p>Manual: el ultrasónico es solo informativo. Automático: obstáculo a 20 cm → reversa limitada hasta 50 cm → giro → avance.</p>
<script>
let held=null,timer=null,pending=null,sending=false,powerTimer=null,powerDirtyUntil=0;
const slider=document.getElementById('power'),powerValue=document.getElementById('powerValue');
function showFirebase(info){let labels={starting:'Iniciando',disabled:'Desactivado',needs_wifi:'Configura el WiFi de Internet',waiting_wifi:'Esperando WiFi',connecting_wifi:'Conectando al WiFi',connected:'Conectado',error:'Error'};document.getElementById('firebase').textContent='Firebase: '+(info?(labels[info.state]||info.state)+(info.error?' | '+info.error:''):'Sin estado')}
['contextmenu','selectstart','dragstart'].forEach(name=>document.addEventListener(name,e=>e.preventDefault()));
function showBattery(b){let message='Batería: medición no conectada';if(b){if(b.state==='error')message='Batería: revisar medición';else if(b.state==='stale')message='Batería: lectura desactualizada';else if(b.voltage!==null){message='Batería: '+b.voltage.toFixed(2)+' V';message+=b.percent===null?' | Detén el carrito para estimar el nivel':' | Nivel orientativo: '+b.percent+'%'}}document.getElementById('battery').textContent=message}
async function send(cmd,power){if(pending&&pending.cmd==='stop'&&cmd!=='stop')return;pending={cmd,power};if(sending)return;sending=true;try{while(pending!==null){let next=pending;pending=null;let c=new AbortController(),t=setTimeout(()=>c.abort(),900);let url='/cmd?c='+encodeURIComponent(next.cmd);if(next.power!==undefined)url+='&p='+next.power;try{await fetch(url,{cache:'no-store',signal:c.signal})}catch(e){}finally{clearTimeout(t)}}}finally{sending=false}}
function release(){held=null;clearInterval(timer);timer=null}
function stop(){release();send('stop')}
function setPower(){clearTimeout(powerTimer);powerDirtyUntil=Date.now()+1500;send('power',slider.value)}
slider.addEventListener('input',()=>{powerValue.textContent=slider.value+'%';powerDirtyUntil=Date.now()+1500;clearTimeout(powerTimer);if(slider.value==='0'){release();setPower()}else powerTimer=setTimeout(setPower,120)});
slider.addEventListener('change',setPower);
document.getElementById('stop').onclick=stop;
document.querySelectorAll('[data-mode]').forEach(b=>b.onclick=()=>{release();send(b.dataset.mode)});
document.querySelectorAll('[data-dir]').forEach(b=>{
b.onpointerdown=e=>{e.preventDefault();b.setPointerCapture(e.pointerId);release();held=b.dataset.dir;send(held);timer=setInterval(()=>{if(held)send(held)},180)};
function up(e){e.preventDefault();if(held)stop()}
b.onpointerup=up;b.onpointercancel=up;b.onlostpointercapture=up;
});
window.addEventListener('blur',()=>{if(held)stop()});
document.addEventListener('visibilitychange',()=>{if(document.hidden&&held)stop()});
async function refresh(){try{let r=await fetch('/status',{cache:'no-store'}),s=await r.json();showBattery(s.battery);showFirebase(s.firebase);if(Date.now()>powerDirtyUntil){slider.value=s.power;powerValue.textContent=s.power+'%'}let front=s.front===null?(s.assumed_clear?'Sin eco: espacio libre supuesto':(s.front_state==='no_echo'||s.front_state==='out_of_range'?'Sin eco: confirmando':s.front_state)):s.front+' cm';let names={f:'Adelante',b:'Atras',l:'Izquierda',r:'Derecha',s:'Parado'};let pins=Object.entries(s.gpio_pwm_requested).map(([pin,value])=>pin+'='+value+'%').join(' | ');document.getElementById('status').textContent='Modo: '+s.mode+' | Estado: '+s.state+'\\nFrente: '+front+' | Listo: '+s.ready+'\\nControl: '+s.source+' | Clientes MQTT: '+s.mqtt_clients+'\\nOrden: '+names[s.requested_command]+' | Salida: '+names[s.motion]+'\\n'+s.reason+'\\nPWM solicitado (sin medicion electrica): '+pins+(s.error?'\\nError: '+s.error:'')}catch(e){document.getElementById('status').textContent='Sin respuesta del ESP32';document.getElementById('battery').textContent='Batería: sin conexión';document.getElementById('firebase').textContent='Firebase: sin conexión con ESP32'}setTimeout(refresh,500)}refresh();
</script></body></html>'''


def response(body, mime='text/plain', status='200 OK'):
    return ('HTTP/1.1 ' + status + '\r\nContent-Type: ' + mime +
            '\r\nCache-Control: no-store\r\nConnection: close\r\nContent-Length: ' +
            str(len(body)) + '\r\n\r\n').encode() + body


async def handle(reader, writer):
    try:
        req = await asyncio.wait_for(reader.readline(), 1)
        if not req:
            return
        parts = req.decode().split(' ')
        path = parts[1] if len(parts) >= 2 else '/'
        if path.startswith('/cmd?'):
            values = {}
            for pair in path.split('?', 1)[1].split('&'):
                key, _, value = pair.partition('=')
                values[key] = value
            cmd = values.get('c')
            if cmd == 'power' and 'p' not in values:
                raise ValueError('Falta potencia')
            apply_command(None if cmd == 'power' else cmd, values.get('p'), 'web')
            writer.write(response(b'OK'))
        elif path == '/status':
            writer.write(response(json.dumps(status_data()).encode(), 'application/json'))
        else:
            writer.write(response(PAGE.encode(), 'text/html; charset=utf-8'))
        await asyncio.wait_for(writer.drain(), 1)
    except ValueError as exc:
        writer.write(response(str(exc).encode(), status='400 Bad Request'))
        await asyncio.wait_for(writer.drain(), 1)
    except Exception as exc:
        print('HTTP:', repr(exc))
    finally:
        writer.close()
        try:
            await asyncio.wait_for(writer.wait_closed(), 1)
        except Exception:
            pass


async def main():
    global mqtt_state
    ap = start_access_point(network, SSID, PASSWORD)
    print('WiFi:', SSID, '| Web: http://' + ap.ifconfig()[0] + '/')
    asyncio.create_task(sensor_loop())
    asyncio.create_task(movement_loop())
    asyncio.create_task(battery_loop())
    asyncio.create_task(firebase_loop())
    web_server = await asyncio.start_server(handle, '0.0.0.0', 80)
    if mqtt_config.ENABLED:
        try:
            broker = LocalMQTT(mqtt_config, lambda cmd, power: apply_command(cmd, power, 'mqtt'), status_data, mqtt_connection)
            mqtt_server = await asyncio.start_server(broker.handle, ap.ifconfig()[0], mqtt_config.PORT)
            mqtt_state = 'listening'
            print('MQTT Dash:', ap.ifconfig()[0], 'puerto', mqtt_config.PORT, '| Topic:', mqtt_config.COMMAND_TOPIC)
        except Exception as exc:
            mqtt_state = 'error: ' + str(exc)
            print('MQTT:', mqtt_state)
    while True:
        print('Modo:', control.mode, 'Estado:', nav.state, 'Frente:', front_cm,
              'Orden:', control.command, 'Salida:', last_motion,
              'Motivo:', motion_reason, 'Potencia:', control.power,
              'MQTT:', mqtt_clients, 'Firebase:', firebase_info['state'],
              'Error Firebase:', firebase_info.get('error'), 'Error:', nav.fault or sensor_error)
        await asyncio.sleep_ms(1500)


if __name__ == '__main__':
    try:
        for pin in motor_pins:
            channel = PWM(pin, freq=1000, duty=0)
            motor_pwm.append(channel)
        asyncio.run(main())
    finally:
        firebase_bridge.running = False
        for channel in motor_pwm:
            set_duty(channel, 0)
            channel.deinit()
        for pin in motor_pins:
            pin.init(Pin.OUT, value=0)
