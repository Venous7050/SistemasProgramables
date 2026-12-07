> Actualización GPS: la sección 5.3 describe ahora la implementación; las demás referencias a GPS reservado reflejan el alcance histórico del sprint MQTT 0.2.

# NAUTILUS — Contratos de comunicación MQTT

**Revisión documental:** 0.2
**Protocolo de aplicación:** `nautilus/v1` · `schema: 1`
**Estado:** decisiones de diseño aprobadas para iniciar implementación; **no constituye evidencia de ejecución sobre hardware**
**Fecha:** 4 de noviembre de 2026
**Documento precedente:** `NAUTILUS_Contratos_MQTT_v1.md` (revisión 0.1)
**Base del contraste:** `reporte_contratos_mqtt_vs_hal.md` (HAL existentes y 122 pruebas unitarias aprobadas según el reporte)

> **Decisión sobre el servo:** como todavía no existe su mecanismo físico, **no se calibrará, no se moverá y no se simulará una posición** en este sprint. Su tópico queda reservado y las órdenes dirigidas a él serán rechazadas explícitamente como `not_calibrated` o `actuator_unavailable`. No se utilizarán ángulos provisionales ni se declarará un cierre seguro no verificado.

## 1. Propósito y alcance

Especificar la comunicación y el comportamiento observable del recorrido:

**Sensor → HAL → aplicación MicroPython → MQTT → Mosquitto → cliente Python → terminal → comando manual → MQTT → aplicación MicroPython → HAL → actuador.**

La arquitectura sigue siendo un **monorepo**, con **servidor Python monolítico modular** y separación **puertos/adaptadores**. Mosquitto es infraestructura externa al proceso Python. `servidor/mqtt_bridge.py` será el punto de entrada de terminal; `servidor/nautilus_server/bootstrap.py` compondrá las dependencias para poder reutilizarlas en una futura API.

**En alcance:** adquisición y publicación de telemetría HAL, validación y presentación en terminal, órdenes de prueba a propulsión y bomba, confirmaciones, estados, reconexión y parada segura cooperativa; soporte documental para servo y GPS no disponibles.

**Fuera de alcance:** interfaz web, FastAPI, Firebase, IA/OpenCV, navegación autónoma, calibración física del servo, HAL de GPS y garantía de seguridad mediante hardware redundante. **Este documento no crea ni implementa clientes MQTT.**

## 2. Registro de decisiones (revisión 0.2)

| ID | Decisión | Consecuencia |
|---|---|---|
| D-01 | Mantener MQTT 3.1.1, Mosquitto, JSON UTF-8 y tópicos `nautilus/v1` | `schema: 1` se conserva; hay que actualizar el documento antes de desplegar cambios incompatibles |
| D-02 | Ampliar la **API pública de la HAL de motores** con `set_throttle(left_pct, right_pct)` | Dos potencias independientes, si el hardware/cableado las admite; conservar métodos existentes |
| D-03 | Gestionar la duración por orden **en la aplicación del firmware** | La HAL conserva el timeout fijo de 2000 ms como respaldo, no como duración del comando |
| D-04 | Mantener el límite continuo de **5000 ms** para la bomba | `duration_ms` de encendido cambia a 100–5000 ms; el plazo por orden lo ejecuta la aplicación |
| D-05 | **No calibrar ni accionar el servo** hasta fabricar su mecanismo | `SERVO_OPEN_ANGLE`, `SERVO_CLOSED_ANGLE` y `SERVO_INITIAL_ANGLE` permanecen indefinidos; órdenes rechazadas y estado desconocido/no disponible |
| D-06 | GPS fuera de la aceptación de este sprint | Tópico reservado, sin coordenadas simuladas; añadir HAL y validación de fix en otra iteración |
| D-07 | No cambiar HAL ultrasónicas ni IMU para ajustar el transporte | El serializador usa estado/contador de intentos y convierte `g` a m/s² una sola vez |
| D-08 | Mantener la coordinación actual de ultrasónicos | Separar frecuencia de **adquisición** de frecuencia de **publicación**; medir el rendimiento real |
| D-09 | Introducir `CommandService` y `CommandSupervisor` locales | Validación, deduplicación, vencimiento y parada ante desconexión, sin meter MQTT en las HAL |
| D-10 | Diferenciar ACK de aceptación, aplicación y finalización | `accepted`, `applied`, `completed`, `rejected`, `failed`, `duplicate` y razones estables |
| D-11 | Publicar estados que distingan disponibilidad y resultado lógico | Nunca afirmar que un servo está `closed` sin haberlo ordenado y validado; las HAL no aportan medición física de posición |
| D-12 | Adaptar directorios al firmware real | Mantener `firmware/main.py`, `firmware/app.py`, `firmware/core/`, `firmware/hal/`, `firmware/lib/`; no crear `firmware/app/` al mismo nivel que `app.py` |

### Decisiones condicionadas por hardware

La API de dos PWM independientes **queda aprobada para implementación**, pero su operación con porcentajes diferentes queda **bloqueada** hasta verificar señales, controlador y cableado. Si el montaje sólo dispone de PWM compartido, la aplicación deberá rechazar las órdenes incompatibles (por ejemplo `left_pct=30`, `right_pct=70`) con `unsupported_capability`; **no convertirlas silenciosamente** en una velocidad común.

Los umbrales físicos de los ultrasónicos, los interbloqueos de bomba y la seguridad eléctrica de las salidas permanecen pendientes de pruebas sobre el prototipo. Las protecciones temporales cooperativas no son garantía de corte si el intérprete o el hardware quedan bloqueados.

## 3. Transporte, identidad y seguridad de red

| Parámetro | Contrato |
|---|---|
| MQTT | 3.1.1 |
| Broker | Mosquitto, proceso o servicio separado |
| Firmware | MicroPython con `umqtt.simple` o implementación compatible; supervisor de enlace separado del transporte |
| Servidor | Python y `paho-mqtt` 2.x con API de callbacks versión 2 |
| Codificación | Un objeto JSON UTF-8 por mensaje; sin video ni blobs |
| `device_id` de ejemplo | `nautilus-01` |
| IDs de cliente de ejemplo | `nautilus-fw-01` y `nautilus-console-01`; deben ser distintos |
| Sesión | `clean_session=True`; resuscribir después de reconexión |
| Keepalive inicial | 30 s; se medirá el tiempo real hasta detectar enlace caído |
| Tamaño máximo de JSON | Propuesta inicial de 1024 bytes, configurada en recepción |
| Seguridad LAN | Usuarios MQTT separados y ACL por rol/tópico; no exponer el puerto 1883 a Internet |
| Credenciales | No guardarlas en Git; proporcionar ejemplos sin secretos |

MQTT 3.1.1 no aporta expiración de mensajes como parte del protocolo. `retain=false` y sesión limpia reducen la posibilidad de recibir órdenes antiguas tras reconexión, pero **no eliminan mensajes tardíos durante una sesión activa**. Los límites temporales y la supervisión son obligatorios.

## 4. Jerarquía de tópicos

**Convención:** `nautilus/v1/{device_id}/{categoria}/{recurso}`. Los ejemplos de la tabla son relativos a `nautilus/v1/nautilus-01/`.

| Recurso | Publica → recibe | QoS | Retain | Estado en sprint |
|---|---|---:|---|---|
| `telemetry/ultrasonic/front` | Firmware → servidor | 0 | No | Implementar |
| `telemetry/ultrasonic/tank` | Firmware → servidor | 0 | No | Implementar |
| `telemetry/imu` | Firmware → servidor | 0 | No | Implementar |
| `telemetry/gps` | Firmware → servidor | 0 | No | Implementado; no publicar lecturas falsas |
| `command/propulsion` | Servidor → firmware | 1 | No | Implementar, sujeto a capacidades físicas |
| `command/pump` | Servidor → firmware | 1 | No | Implementar, con límites e interbloqueos validados |
| `command/servo` | Servidor → firmware | 1 | No | **Reservado; rechazar toda actuación** |
| `ack` | Firmware → servidor | 1 | No | Implementar |
| `state/actuators` | Firmware → servidor | 1 | No | Implementar, incluso con actuadores no disponibles |
| `status` | Firmware / LWT → servidor | 1 | Sí | Implementar |

**Suscripciones:** firmware a `nautilus/v1/{device_id}/command/+`; servidor a `nautilus/v1/+/telemetry/#`, `nautilus/v1/+/ack`, `nautilus/v1/+/state/#` y `nautilus/v1/+/status`.

## 5. Convenciones de mensajes y telemetría

Para telemetría, son obligatorios `schema:1`, `seq` (entero >=0), `ticks_ms` (ticks del firmware, **no fecha UTC**) y `valid` (booleano). `seq` cuenta **publicaciones por fuente**, incluidas lecturas inválidas; puede reiniciarse al reiniciar la placa. Se recomienda añadir `boot_id` más adelante si hay necesidad de correlacionar reinicios. El servidor anotará su propia hora de recepción UTC (`received_at`).

**Regla de datos frescos:** sólo publicar como lectura nueva una adquisición cuya marca de intento/contador no haya sido consumida. Si falla un intento, publicar `valid:false` y valor `null`, sin reutilizar como vigente `last_distance_cm` ni `last_sample`. Si `update()` devuelve `None` porque todavía no toca medir, **no inventar un fallo**.

### 5.1. Ultrasónico frontal y tanque

Tópicos distintos; mismo esquema:

```json
{"schema":1,"seq":102,"ticks_ms":25460,"valid":true,"distance_cm":35.7}
```

Error de intento:

```json
{"schema":1,"seq":103,"ticks_ms":25660,"valid":false,"distance_cm":null,"error":"timeout"}
```

- La distancia se expresa en **cm** y para una lectura válida es positiva y finita; cero no es un código de error.
- `error` usa códigos de máquina estables, p. ej. `timeout`, `out_of_range`, `read_error`; no usar únicamente texto de diagnóstico libre.
- `ticks_ms` representa el intento actual, no la última lectura exitosa. Utilizar `time.ticks_diff()` para diferencias y desbordamientos.
- La medición del tanque representa distancia sensor-superficie, **no** porcentaje ni volumen hasta calibrar geometría.

### 5.2. IMU HW-290 / MPU6050

```json
{
  "schema":1,"seq":104,"ticks_ms":25860,"valid":true,
  "accel_m_s2":{"x":0.12,"y":-0.08,"z":9.78},
  "gyro_deg_s":{"x":0.5,"y":-0.3,"z":0.1}
}
```

Para convertir la salida de la HAL actual:

```text
accel_m_s2[eje] = sample["accel"][eje] * 9.80665
 gyro_deg_s[eje] = sample["gyro"][eje]
```

No reconvertir el giróscopo a rad/s ni volver a escalar los registros de bajo nivel. Roll y pitch pueden permanecer disponibles internamente, sin introducirlos en el contrato de esta revisión. No declarar rumbo absoluto (yaw) no implementado.

Error de intento:

```json
{"schema":1,"seq":105,"ticks_ms":26010,"valid":false,"accel_m_s2":null,"gyro_deg_s":null,"error":"read_error"}
```

**Pendiente de hardware:** confirmar el valor configurado `WHO_AM_I=0x72` frente al valor por defecto `0x68` de la HAL y las escalas reales del dispositivo. No es una discrepancia de transporte, pero sí de validez de la medición.

### 5.3. GPS — telemetría implementada

`telemetry/gps` publica QoS 0 sin retención: `schema`, `seq`, `ticks_ms`,
`valid`, `fix`, `latitude_deg`, `longitude_deg`. Con fix válido ambos booleanos
son true y las coordenadas son grados decimales finitos en rangos geográficos.
Sin fix o ante error ambos son false, las coordenadas son null y `error` es
`no_fix` o `read_error`. Se publican sólo nuevas mediciones; el silencio no
garantiza frescura. La posición procede de GGA con checksum verificado.

### 5.4. Periodicidad de publicación (objetivos iniciales)

| Fuente | Publicación objetivo | Consideraciones |
|---|---:|---|
| Ultrasónico frontal | 200 ms (5 Hz) | Validar que el coordinador realmente produce datos nuevos a ese ritmo |
| Ultrasónico de tanque | 1000 ms (1 Hz) | Sin ralentizar el muestreo frontal por cambiar directamente el turno de adquisición |
| IMU | 200 ms (5 Hz) | Publicar sólo intentos frescos |
| GPS | 1000 ms | Sólo mediciones nuevas; configurable |

La adquisición ultrasónica conserva, por ahora, la configuración actual: ambos sensores tienen intervalo mínimo de 100 ms y el coordinador alterna intentos con separación >=60 ms; **no cambiar un intervalo de adquisición a 1000 ms** porque el planificador round-robin estricto puede bloquear turnos del frontal. Separar temporizadores de **lectura** y **publicación**. Las frecuencias son objetivos a medir, no garantías de latencia.

## 6. Comandos y semántica temporal

Todos los comandos son objetos JSON con `schema:1`, `command_id` único generado por el servidor y campos específicos del actuador. Los comandos se publican con QoS 1, `retain=false`.

**Inicio de plazo:** el plazo de ejecución comienza cuando el firmware **acepta** y aplica la orden localmente, no cuando Python la publica. La aplicación usa un reloj monotónico local y `ticks_add()`/`ticks_diff()`. Si no se puede programar el plazo de seguridad, **no se inicia** el actuador.

**Validación:** debe completarse antes de tocar la HAL. Un duplicado de `command_id` **no ejecuta nuevamente** ni renueva el plazo. La caché de IDs puede perderse al reiniciar; por eso los comandos se diseñan como estado deseado y se emplean estados de arranque seguro.

### 6.1. Propulsión — `command/propulsion`

```json
{"schema":1,"command_id":"cmd-101","left_pct":30,"right_pct":70,"duration_ms":500}
```

- `left_pct` y `right_pct`: números finitos de **0 a 100**, sólo avance en v1; negativos rechazados.
- **Movimiento:** cuando algún porcentaje es mayor que cero, `duration_ms` es entero **100–1000 ms**.
- **Parada inmediata:** si ambos porcentajes son cero, se permite omitir `duration_ms` y se ejecuta `stop()` sin esperar temporizador.
- Un comando nuevo, válido y con un **ID nuevo** reemplaza las velocidades y el vencimiento anteriores.
- Un ID repetido nunca renueva el plazo.
- La HAL añadirá `set_throttle(left_pct, right_pct)`; `forward`, `left_forward`, `right_forward` y `stop` siguen disponibles.
- El timeout fijo existente `MOTOR_COMMAND_TIMEOUT_MS=2000` se conserva como **límite de respaldo**, condicionado a que `update()` siga ejecutándose, no como plazo del mensaje.
- Si el montaje no admite dos PWM realmente independientes, órdenes como `(30,70)` serán rechazadas con `unsupported_capability`; no degradar silenciosamente a `(30,30)` ni `(70,70)`.

### 6.2. Bomba — `command/pump`

Encender por tiempo limitado:

```json
{"schema":1,"command_id":"cmd-102","enabled":true,"duration_ms":3000}
```

Apagar:

```json
{"schema":1,"command_id":"cmd-103","enabled":false}
```

- Si `enabled:true`, `duration_ms` es obligatorio, entero **100–5000 ms**. **No** se admite 10000 ms.
- Si `enabled:false`, se omite `duration_ms`; `off()` se ejecuta inmediatamente y es idempotente.
- Con bomba apagada, una orden de encendido válida inicia un nuevo plazo.
- Con bomba encendida, el **mismo ID** es duplicado y no modifica el plazo.
- Con bomba encendida, un **ID distinto** que solicite encendido se rechaza con `busy`, sin ampliar la operación.
- Una orden de apagado válida se ejecuta incluso mientras hay activación en curso.
- Un plazo expirado provoca `off()` desde la aplicación; el límite continuo de 5000 ms de la HAL permanece como respaldo cooperativo.
- Antes de activar físicamente la bomba, validar alimentación, control eléctrico e interbloqueos que correspondan al montaje (por ejemplo, restricciones de nivel o funcionamiento en seco). **No se afirma que esos interbloqueos ya existan**; en ausencia de condiciones mínimas comprobadas, rechazar con `unsafe_state`.

### 6.3. Servo — `command/servo` (reservado, deshabilitado)

**No se calibrará por ahora:** todavía no existe el mecanismo físico que determine posiciones válidas de apertura, cierre e inicio.

Contrato semántico futuro, **solo para documentar**:

```json
{"schema":1,"command_id":"cmd-104","position":"closed"}
```

Durante este sprint:

1. No establecer ángulos arbitrarios ni suponer que 0° y 180° son seguros.
2. Mantener `SERVO_OPEN_ANGLE`, `SERVO_CLOSED_ANGLE` y `SERVO_INITIAL_ANGLE` sin calibrar.
3. No inicializar o habilitar PWM del servo para moverlo, incluso ante reconexión o parada de seguridad.
4. Si se recibe una orden de servo reconocida y con `command_id` válido, emitir `ack` con `result:"rejected"`, `reason:"not_calibrated"`; si el dispositivo no está presente, se podrá usar `actuator_unavailable`.
5. Publicar disponibilidad **false** y `position:"unknown"`, sin afirmar `closed` ni `open`.
6. No exigir ejecución de servo para aprobar el sprint MQTT; sí comprobar el rechazo y el estado reportado.

**Evolución:** cuando el mecanismo exista, medir posiciones, topes, alimentación, capacidad de sostener posición, posición segura, y añadir pruebas antes de cambiar `available` a `true`.

## 7. ACK, estados y disponibilidad

### 7.1. Confirmaciones `ack`

Ejemplo de ejecución aceptada:

```json
{"schema":1,"command_id":"cmd-102","actuator":"pump","result":"applied","reason":null}
```

Ejemplo de rechazo del servo:

```json
{"schema":1,"command_id":"cmd-104","actuator":"servo","result":"rejected","reason":"not_calibrated"}
```

**Vocabulario de resultados:**

| Resultado | Significado |
|---|---|
| `accepted` | Validación positiva y comando admitido para procesamiento |
| `applied` | La HAL informó que aplicó la salida lógica solicitada |
| `completed` | Finalizó el plazo o una orden de parada y el firmware ordenó desactivar la salida |
| `rejected` | El firmware no admitió el comando; **sin actuación** |
| `failed` | Error después de la admisión o durante la ejecución |
| `duplicate` | `command_id` ya conocido; no se vuelve a ejecutar ni se reinicia el plazo |

Para una operación temporizada puede haber más de un ACK con el mismo ID: por ejemplo, `applied` al inicio y `completed` cuando se ordena la parada. Un `duplicate` es un resultado de recepción, **no reemplaza** el estado real del actuador. El servidor debe correlacionar por `command_id` y soportar mensajes fuera de orden o faltantes. No hay garantía de ejecución física comprobada por sensor.

**Códigos `reason` iniciales:** `invalid_payload`, `out_of_range`, `unknown_command`, `unsafe_state`, `unsupported_capability`, `not_calibrated`, `actuator_unavailable`, `busy`, `internal_error`. Si el mensaje mal formado no permite obtener un `command_id` confiable, se registra y se descarta; no se inventa correlación.

### 7.2. `state/actuators`

Ejemplo de **estado lógico**, no lectura física de posición:

```json
{
  "schema": 1,
  "propulsion": {"available": true, "left_pct": 0, "right_pct": 0},
  "pump": {"available": true, "enabled": false},
  "servo": {"available": false, "position": "unknown", "reason": "not_calibrated"}
}
```

- `available:true` sólo si la HAL está habilitada, inicializada y autorizada para el modo actual. Si el dispositivo está deshabilitado o falló la inicialización: `available:false` y `reason` adecuado.
- Los porcentajes de propulsión reflejan **salidas lógicas aplicadas**, no el campo `_speed` conservado tras `stop()` ni velocidades físicas medidas.
- `enabled` de bomba representa salida de mando, no un sensor de caudal.
- La posición del servo permanece `unknown`; un objetivo configurado no es realimentación física.
- Publicar estado al conectar, después de cambios de salida y después de cortes por plazo/fallo. QoS 1, sin retención.
- El ejemplo con propulsión y bomba `available:true` representa un dispositivo ya validado. **El reporte indica que la configuración actual tiene todos los componentes deshabilitados**, por lo que no se debe copiar ese ejemplo como estado inicial real.

### 7.3. `status` y LWT

Estado de conexión normal (`retain=true`, QoS 1):

```json
{"schema":1,"online":true}
```

LWT configurado antes de conectar, publicado por Mosquitto ante desconexión no planificada:

```json
{"schema":1,"online":false}
```

Cuando sea posible, publicar `online:false` también antes de una desconexión planificada. Este estado indica **conectividad MQTT**, no disponibilidad funcional de sensores o actuadores; la detección puede tardar hasta el keepalive u otra condición del broker.

## 8. Supervisor local y comportamiento ante fallos

Se introduce un `CommandSupervisor` para gestionar de forma cooperativa:

1. Vencimiento de propulsión y bomba, independiente del servidor.
2. Comprobación frecuente de conectividad WiFi/MQTT; al detectar pérdida, llamar a `motors.stop()` y `pump.off()`.
3. Arranque seguro **antes de habilitar comandos remotos**.
4. Bloqueo de actuadores no disponibles; el servo permanece deshabilitado y en estado desconocido.
5. Detección de errores operativos y publicación de estado cuando sea posible.

El supervisor no debe dejarse bloqueado por reconexiones de red, lecturas I2C, calibraciones ni esperas prolongadas. Las HAL existentes dependen de llamadas periódicas a `update()`; por tanto, **los cortes siguen siendo cooperativos**, no garantías temporales duras. Medir la latencia máxima entre actualizaciones y ante caída de enlace. Si el riesgo físico exige corte ante bloqueo del intérprete, estudiar watchdog y/o corte eléctrico independiente.

**Máquina de estados mínima:** `INIT` → `DISCONNECTED` → `READY` → `EXECUTING`, con transición a `SAFE_STOP` ante vencimiento, falla o desconexión; el regreso a `READY` requiere reevaluar condiciones. `SAFE_STOP` no emite órdenes al servo sin calibrar.

**Inicialización degradada:** no toda falla de sensor debe terminar el proceso, pero las funciones que dependan de ese sensor deben quedar deshabilitadas. Propulsión y bomba jamás se anuncian disponibles si no se inicializan de forma segura. La lógica de arranque degradado está **por implementar**; la implementación observada todavía puede abortar ante fallos de inicialización.

**Configuración real:** antes de probar comandos, habilitar explícitamente los componentes deseados y verificar que las salidas tengan un estado eléctrico seguro durante encendido/reinicio. No asumir que `config.py` ya lo hace: el reporte encontró los componentes normales deshabilitados.

## 9. Validación, deduplicación y tolerancia a fallos

1. Limitar tamaño, decodificar UTF-8 y JSON; rechazar datos que no sean objetos JSON.
2. Validar tópicos conocidos, `schema`, campos requeridos, tipos y rangos; tratar `bool` separado de los tipos numéricos de Python.
3. Rechazar `NaN`, infinitos, porcentajes negativos, duración fuera de límites y comandos desconocidos.
4. Validar la disponibilidad de cada HAL, las condiciones de seguridad y el estado operacional **antes** de actuar.
5. Deduplicar por combinación de identidad de dispositivo/origen y `command_id` según la implementación; mantener caché acotada. Los IDs deben ser únicos durante la ventana de operación.
6. Un duplicado no renueva duración ni produce nuevamente movimiento, bombeo o cambio de posición.
7. Para lecturas fallidas, enviar `valid:false` con `null`; distinguir falla nueva de ausencia de una lectura programada.
8. Si un comando no puede validarse, no tocar la HAL; emitir ACK de rechazo sólo cuando haya ID utilizable.
9. Al perder y recuperar conexión, detener actuadores controlados y reconstruir suscripciones; nunca reanudar órdenes anteriores automáticamente.
10. Los errores de decodificación o de una fuente no deben terminar el cliente Python; registrar el tópico y motivo en terminal.

La caché de deduplicación en RAM se pierde al reiniciar: no es garantía de exactamente-una-vez. Las políticas de reintento desde Python deben evitar reutilizar IDs para órdenes de significado distinto.

## 10. Organización de directorios adaptada al repositorio

El firmware real **no** usa `firmware/esp32/`, y ya tiene `app.py`; por tanto, la propuesta anterior se ajusta para evitar una carpeta `app/` con el mismo nombre.

```text
nautilus/
├── firmware/
│   ├── main.py                  # existente; punto de entrada
│   ├── app.py                   # existente; ciclo cooperativo
│   ├── config.py                # existente; sin credenciales en Git
│   ├── hal/                     # HAL actuales; cambios mínimos en motores
│   ├── lib/                     # bibliotecas actuales
│   ├── core/
│   │   ├── components.py        # composición; devolver referencias explícitas
│   │   ├── tank_level.py        # existente
│   │   ├── command_service.py   # nuevo; valida y ejecuta intenciones
│   │   ├── command_supervisor.py# nuevo; plazos y desconexión
│   │   └── mqtt/
│   │       ├── client.py        # nuevo; transporte y reconexión
│   │       ├── telemetry_publisher.py
│   │       ├── command_subscriber.py
│   │       └── serializer.py
│   └── tests/
│       └── unit/
├── servidor/
│   ├── mqtt_bridge.py           # entrada de terminal; archivo exigido
│   ├── requirements.txt         # dependencias; archivo exigido
│   ├── .env.example
│   ├── nautilus_server/
│   │   ├── __init__.py
│   │   ├── config.py
│   │   ├── bootstrap.py          # composición reutilizable por API futura
│   │   ├── application/
│   │   │   ├── telemetry_service.py
│   │   │   └── command_service.py
│   │   ├── ports/
│   │   │   ├── telemetry_output.py
│   │   │   └── command_publisher.py
│   │   └── adapters/
│   │       ├── mqtt/
│   │       │   ├── client.py
│   │       │   ├── telemetry_subscriber.py
│   │       │   └── command_publisher.py
│   │       └── console/
│   │           ├── telemetry_output.py
│   │           └── command_input.py
│   └── tests/
│       ├── unit/
│       └── integration/
├── infra/
│   └── mosquitto/
│       └── mosquitto.conf
└── docs/
    └── mqtt/
        └── contracts.md         # este documento, versión 0.2
```

**No se crea aún:** frontend `web/`, API HTTP, Firebase, `servidor/ia/` funcional, módulo GPS o lógica de movimiento del servo. Si se exige la carpeta `servidor/ia/` por rúbrica, reservarla con un README sin simular una implementación.

**Regla arquitectónica:** las HAL no conocen JSON ni MQTT. `core/` del firmware orquesta las HAL; `core/mqtt/` adapta a transporte. En el servidor, `application/` utiliza puertos sin importar Paho ni terminal y `bootstrap.py` conecta adaptadores. En el futuro, FastAPI tendrá su propio punto de entrada y reutilizará servicios, no copiará el bridge.

## 11. Criterios de aceptación revisados (solo sprint MQTT)

| ID | Escenario | Evidencia esperada |
|---|---|---|
| A-01 | Conexión del dispositivo y servidor a Mosquitto | Ambas sesiones y suscripciones visibles, IDs distintos |
| A-02 | Telemetría de ambos ultrasónicos e IMU | **Tres sensores físicos**, cuatro fuentes sólo cuando exista GPS; valores válidos con unidades y fuente |
| A-03 | Intento fallido de sensor | `valid:false`, `null`, código estable; otro sensor sigue funcionando si su inicialización lo permite |
| A-04 | IMU | Conversión g→m/s² una única vez, con prueba unitaria |
| A-05 | Comando de propulsión aceptado | ACK correlacionado y PWM por motor si hardware lo soporta; sino rechazo explícito de capacidad |
| A-06 | Orden temporizada de motor | Corte al vencimiento solicitado; HAL de 2000 ms es respaldo |
| A-07 | Bomba ON/OFF | Duración de encendido <=5000 ms, `busy` ante otro ON activo, y corte local |
| A-08 | Comando de servo | **Rechazo `not_calibrated`, ninguna orden PWM ni movimiento**, `position:unknown` |
| A-09 | Duplicado MQTT | No extiende plazos ni repite operaciones; ACK de duplicado |
| A-10 | Error de payload | Rechazo y ninguna modificación de HAL |
| A-11 | Pérdida de WiFi/MQTT | Detención local detectada de motor/bomba, sin reanudar al conectar; latencia medida |
| A-12 | Disponibilidad LWT | `status` informa offline cuando el broker detecta desconexión |
| A-13 | Terminal Python | Lecturas, errores, ACK y estados visibles; permite órdenes manuales sin web/API |
| A-14 | Regresión HAL | Conservar las 122 pruebas unitarias existentes y agregar nuevas pruebas de las extensiones |

**No son aceptación de este sprint:** GPS funcional, servo calibrado y moviéndose, dos PWM físicamente independientes sin verificación eléctrica, navegación autónoma o corte garantizado mientras el intérprete está bloqueado.

## 12. Plan de implementación posterior (sin implementarlo en este documento)

1. **HAL y configuración:** ampliar control independiente de motores conservando su API; verificar soporte físico; dejar el servo deshabilitado; preparar condiciones seguras para bomba y motor.
2. **Aplicación del firmware:** composición que devuelva referencias, `CommandService`, `CommandSupervisor`, plazos, deduplicación y estados.
3. **Telemetría:** serializadores con control de frescura, conversiones de IMU y publicación desacoplada de adquisición.
4. **Transporte:** cliente MQTT de MicroPython, Paho en Python, Mosquitto, LWT, terminal, reconexión y pruebas extremo a extremo.
5. **Evidencia:** registrar resultados, fallos, latencias de parada y pruebas físicas para cerrar los riesgos pendientes.

## 13. Pendientes explícitos / decisiones no inventadas

- Verificar que el hardware real ofrezca PWM independiente para cada motor y que los GPIO de control sean seguros al encender.
- Confirmar los interbloqueos reales de la bomba, las condiciones eléctricas y el límite continuo aprobado experimentalmente.
- Medir la latencia del ciclo cooperativo y del detector de pérdida de enlace.
- Confirmar identificación y escalas físicas de la IMU (`WHO_AM_I` configurado `0x72` frente a valor por defecto `0x68`).
- Determinar distancias útiles y periodicidad efectiva de los ultrasónicos.
- **Servo:** ningún ángulo ni posición segura se decidirá hasta que exista el mecanismo y pueda calibrarse; el contrato solo reserva su interfaz futura.
- **GPS:** implementar y validar HAL cuando entre en alcance; no crear telemetría ficticia.
- Ajustar credenciales, ACL y configuración concreta de Mosquitto durante la integración.

---

### Historial de revisiones

| Revisión | Resumen |
|---|---|
| 0.1 | Propuesta inicial de tópicos, mensajes, QoS, temporizadores y estructura general |
| **0.2** | Alineación con HAL inspeccionadas: control independiente condicionado, plazos locales, bomba <=5 s, servo **deshabilitado y sin calibración**, GPS diferido, frescura de telemetría, ACK/estados explícitos y rutas compatibles con repositorio existente |

**Regla de versionado:** `0.2` es la versión de este **documento**, mientras que `nautilus/v1` y `schema: 1` designan la versión de **protocolo** propuesta, todavía no desplegada. Si se modifica de forma incompatible después de su implementación, deberá versionarse formalmente el contrato de mensajes.

### Extensión: sensor óptico de tanque

`telemetry/optical/tank` es una fuente QoS 0 sin retención. Incluye `schema`,
`seq`, `ticks_ms`, `valid`, `distance_cm`, `voltage_v` (voltaje estimado del
sensor, antes de divisor) y `fill_percent`. Si `valid` es true, distancia y
voltaje son finitos y `fill_percent` es null sin calibración o un valor entre
0 y 100. Si es false, los tres campos son null y `error` es `out_of_range` o
`read_error`. La distancia es aproximada y no confirma que la superficie esté
dentro del rango físico; consultar las limitaciones del firmware. Solo debe
habilitarse una fuente de tanque, óptica o ultrasónica.
