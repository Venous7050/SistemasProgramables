# MQTT NAUTILUS v1

Implementación de [los contratos 0.2](contracts.md), con firmware cooperativo,
servidor Python modular y Mosquitto externo. La revisión documental es 0.2;
los mensajes mantienen `nautilus/v1` y `schema: 1`.

**Configuración actual:** motores y bomba habilitados, junto con un
[bypass manual del servo](manual_actuators.md) solicitado después de la revisión
0.2. Ese documento describe los comandos por ángulo y qué archivos actualizar.

## Preparar Mosquitto

Se necesitan los ejecutables `mosquitto` y `mosquitto_passwd`. Desde la raíz del
repositorio, crear usuarios separados; los siguientes comandos solicitan la
contraseña sin escribirla en argumentos ni guardarla en Git:

```sh
mosquitto_passwd -c infra/mosquitto/passwords nautilus-fw-01
mosquitto_passwd infra/mosquitto/passwords nautilus-console-01
mosquitto -c infra/mosquitto/mosquitto.conf -v
```

`-c` se usa sólo al crear un archivo nuevo: reemplaza un archivo existente.
La configuración usa rutas relativas a la raíz del repositorio. El usuario del
proceso Mosquitto debe poder leer el archivo de contraseñas y la ACL. Para un
servicio instalado, adaptar las rutas a absolutas y sus permisos. El ejemplo
escucha en las interfaces del host en 1883 para uso LAN; restringirlo a la red
del prototipo y no abrir ese puerto hacia Internet. La ACL permite al firmware
leer sus comandos y escribir sus resultados; la consola sólo escribe comandos
para `nautilus-01`. Ajustar identidades y ACL juntas al agregar dispositivos.

## Terminal Python

Requiere Python 3 y Paho 2.x. Desde la raíz del repositorio:

```sh
python3 -m venv .venv
.venv/bin/pip install -r servidor/requirements.txt
cp servidor/.env.example servidor/.env
```

Editar `servidor/.env` con el host LAN, usuario y contraseña reales. Cargarlo en
el entorno antes de iniciar; el bridge no interpreta archivos `.env`:

```sh
set -a
. servidor/.env
set +a
.venv/bin/python servidor/mqtt_bridge.py
```

Si una contraseña contiene espacios o caracteres de shell, entrecomillarla en
el archivo de entorno. No guardar secretos en Git.

La consola muestra cada recepción como JSON con dispositivo, recurso, mensaje
y `received_at` UTC. Los `ticks_ms` siguen siendo ticks de la placa. Comandos:

```text
propulsion 30 30 500
propulsion 30 70 500
stop
pump on 3000
pump off
servo closed
help
quit
```

Cada orden genera un ID nuevo y se valida antes de publicarse con QoS 1 sin
retención. `servo closed` permite comprobar su rechazo; nunca mueve un servo.
Los mensajes recibidos inválidos se registran sin terminar el consumidor. El
historial de hasta 256 comandos conserva los ACK observados por dispositivo/ID;
un `duplicate` o ACK atrasado no hace retroceder el resultado de ejecución.
No hay reintentos automáticos de comandos. Al perder enlace, se descarta la
instancia Paho y sus pendientes antes de abrir una nueva sesión limpia. Si la
consola está desconectada, rechaza el envío; al reconectar resuscribe las cuatro
familias de tópicos. Salir de la consola deja actuar los plazos locales del
firmware; `stop` y `pump off` permiten pedir cortes antes de salir.

## Firmware MicroPython

Copiar el contenido de `firmware/` a la raíz de la ESP32, conservando `core/`,
`hal/` y `lib/`. No copiar las pruebas unitarias. Copiar `secrets.py.example`
como `secrets.py` **en la placa** y completar WiFi y credenciales del firmware.
El host MQTT es una **IPv4 numérica**, para evitar DNS bloqueante en el ciclo.
El cliente implementa MQTT 3.1.1 con sockets no bloqueantes; no requiere instalar
`umqtt.simple`. Usa `socket`, `select.poll`, `errno`, `json`, `network` y ticks
MicroPython. Su compatibilidad en el puerto ESP32 debe verificarse en la placa.

En `config.py`, habilitar `MQTT_ENABLED = True`. La disponibilidad de
cada componente depende de sus flags y del éxito de su inicialización. La ruta MQTT registra
un `MQTTRuntime` en `App`; `register_components()` devuelve esa instancia con
referencias `motors`, `pump`, `ultrasonics`, `imu`, `service` y `supervisor`.
Con MQTT deshabilitado conserva la composición anterior y su retorno de bomba.

Antes de permitir actuación, verificar el montaje y habilitar explícitamente:

| Configuración | Efecto |
|---|---|
| `MOTORS_ENABLED` | Crear e inicializar HAL de motores en cero |
| `MOTOR_REMOTE_AUTHORIZED` | Autorizar propulsión remota tras validación eléctrica |
| `MOTOR_INDEPENDENT_PWM_VERIFIED` | Permitir porcentajes diferentes; sin verificación se rechazan |
| `PUMP_ENABLED` | Crear e inicializar la salida de bomba apagada |
| `PUMP_REMOTE_AUTHORIZED` | Declaración local de condiciones eléctricas e interbloqueos comprobados |
| `ULTRASONIC_FRONT_ENABLED`, `ULTRASONIC_TANK_ENABLED`, `IMU_ENABLED` | Adquirir fuentes físicas de telemetría |

`PUMP_REMOTE_AUTHORIZED` no implementa un sensor de nivel ni un interbloqueo
eléctrico. Mantenerlo en `False` mientras no existan condiciones mínimas
comprobadas. `MQTTRuntime(pump_safe=...)` permite además inyectar una condición
local dinámica y falla en cerrado si ésta falla. Si el montaje requiere una
restricción de nivel/funcionamiento en seco, conectarla en la composición antes
de habilitar la bomba. La configuración local actual activa ese permiso manual por solicitud del usuario.

`SERVO_OPEN_ANGLE`, `SERVO_CLOSED_ANGLE` y `SERVO_INITIAL_ANGLE` permanecen `None`.
Sin `SERVO_CALIBRATION_BYPASS`, la ruta remota no construye la HAL del servo.
Con el bypass manual actual se aceptan `servo 90` y `servo off`, manteniendo
`position:unknown` y `calibrated:false`; `open`/`closed` siguen rechazados.
No existe productor GPS ni datos ficticios.

## Diagnóstico de conexión en Thonny

La IP de `MQTT_HOST` debe ser la IPv4 LAN de la computadora donde corre
Mosquitto. Por ejemplo, si la computadora muestra `192.168.100.13`, usar esa
misma dirección; `192.168.1.13` pertenece a otra subred en una LAN /24.
Guardar `secrets.py` en el dispositivo y reiniciar para cargar sus cambios.

Tras actualizar el firmware, copiar **los archivos modificados al dispositivo**:
`core/mqtt/client.py`, `core/mqtt/runtime.py` y `config.py`. Conservar las opciones
locales de componentes y los permisos de actuación al copiar configuración.
Una modificación en el archivo de la computadora no actualiza por sí sola la
copia de la ESP32. Copiar con la aplicación detenida y reiniciar al terminar.

El cliente evita borrar porciones de `bytearray`, operación no admitida por el
MicroPython observado en la placa. Conserva el resto del paquete con slicing.
Las pruebas reproducen esta limitación, además de paquetes fragmentados y varios
paquetes recibidos juntos; la verificación en CPython no sustituye la de la placa.

WiFi y MQTT tienen temporizadores separados. `WIFI_CONNECT_TIMEOUT_MS=15000`
permite completar asociación/DHCP sin llamadas `connect()` superpuestas. Al
vencer, se llama a `disconnect()` y se esperan `WIFI_RECONNECT_MS=2000` antes de
volver a intentar. También se espera un intento del driver que ya esté en curso.
Esta coordinación considera los [reintentos internos documentados del ESP32](https://docs.micropython.org/en/latest/esp32/quickref.html#networking).
No hay esperas con `sleep` en este flujo y el supervisor sigue actualizándose.

El arranque debe mostrar mensajes separados como:

```text
WiFi: iniciando conexión
WiFi conectado; IP=192.168.100.20
MQTT: conectando a 192.168.100.13:1883
MQTT conectado; suscripción de comandos confirmada
```

Si vence MQTT, el mensaje incluye la fase: `TCP` (conexión al host/puerto),
`CONNACK` (espera de respuesta a CONNECT) o `SUBACK` (espera de confirmación de
suscripción). Comprobar en la computadora del broker:

```sh
ss -ltnp '( sport = :1883 )'
```

El listener debe aceptar conexiones por la interfaz LAN, y la ESP32 debe poder
alcanzarlo. Los errores `WiFi: ...` se diagnostican antes de la conexión al broker.

## Plazos, fallos y telemetría

- Propulsión: plazo de 100–1000 ms calculado antes de activar la HAL; un ID nuevo
  reemplaza velocidades/plazo. `set_throttle` valida ambos porcentajes antes de
  escribir. La API anterior y el respaldo cooperativo de 2000 ms se conservan.
- Bomba: plazo de 100–5000 ms; otro ON con ID nuevo recibe `busy`. OFF es
  inmediato. El límite HAL de 5000 ms permanece como respaldo.
- Caché de 128 IDs por dispositivo en RAM; los IDs activos se comprueban aunque
  salgan de la ventana del historial. Ningún duplicado activo renueva su plazo.
  La caché se pierde al reiniciar y los IDs antiguos salen de su ventana finita.
- El supervisor corre antes de adquirir y antes/después de atender la red.
  Revisa WiFi, plazos y estado MQTT. Al desconectar o fallar corta motor/bomba,
  quita pulsos del servo si está en modo de prueba y no reanuda órdenes al reconectar. Un fallo operativo
  de corte bloquea nuevas actuaciones hasta reiniciar/diagnosticar.
- El transporte tiene buffers/colas acotados, sesión limpia, LWT offline retenido,
  keepalive de 30 s y timeout inicial de 2000 ms para negociación, PUBACK o PINGRESP.
  No espera activamente respuestas del broker; una cola saturada causa corte y
  reconexión. Descarta comandos retenidos al resuscribir y los recibidos con QoS 0.
- Motores/bomba inicializan apagados antes de abrir la red. Un fallo de una fuente
  deja las demás funcionando si puede cerrarse el recurso que falló. Los
  ultrasónicos que inicializan correctamente conservan su coordinador HAL, sin
  variar intervalos de adquisición (100 ms por sensor y separación >=60 ms).
- Sólo se publican contadores de intento no consumidos. Cada publicación de una
  fuente incrementa su `seq`, incluso si es inválida. Se toma el intento más
  reciente disponible al vencer su intervalo de publicación; no se encolan todos
  los intentos intermedios. Una falla usa `null`, nunca el último éxito conservado.
  Si no hay un nuevo intento, no se publica un fallo ficticio. IMU convierte g a
  m/s² una vez y conserva el gyro en grados/s. Tanque sigue siendo distancia en cm.
- Estado de actuadores: al conectar, cambiar salidas/disponibilidad o cortar por
  plazo/fallo. Refleja PWM aplicado, no `_speed` retenido después de parar ni
  movimiento físico. `online` sólo describe conectividad MQTT.

Los plazos y los cortes siguen siendo **cooperativos**. Un bloqueo del intérprete,
I2C o hardware puede retrasarlos. No se han calibrado ni validado salidas,
escalas, interbloqueos o latencias sobre el prototipo. Ver pendientes del contrato
para la IMU `WHO_AM_I=0x72`, el montaje del puente H y los sensores ultrasónicos.

## Pruebas reproducibles

```sh
PYTHONDONTWRITEBYTECODE=1 python3 firmware/tests/run_unit.py
PYTHONDONTWRITEBYTECODE=1 PYTHONPATH=servidor .venv/bin/python -m unittest discover -s servidor/tests/unit -v
PYTHONDONTWRITEBYTECODE=1 .venv/bin/python -m unittest discover -s servidor/tests/integration -v
```

La integración inicia Mosquitto en **localhost y un puerto efímero**, con usuarios,
ACL y archivos temporales. Necesita permiso local para abrir sockets. Sus HAL
son dobles de prueba y nunca acceden a GPIO. No toca el broker LAN ni sus
credenciales. Si faltan Mosquitto/Paho, se omite con un motivo explícito.
Ver [evidencia y limitaciones](verification.md).

Referencias de las APIs usadas: [Paho 2.x](https://eclipse.dev/paho/clients/python/docs/),
[cliente Paho](https://eclipse.dev/paho/files/paho.mqtt.python/html/client.html),
[sockets MicroPython](https://docs.micropython.org/en/latest/library/socket.html),
[ticks](https://docs.micropython.org/en/latest/library/time.html) y
[configuración Mosquitto](https://mosquitto.org/man/mosquitto-conf-5.html).
