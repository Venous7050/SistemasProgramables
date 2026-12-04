# MEOWGUARD: MQTT Dash por el WiFi del ESP32

## Cargar el firmware

Con MemoryError, usar **MEOWGUARD_firmware_ligero.zip**: extraer y copiar todos sus .py e index.html al ESP32; editar el WiFi al principio del main.py del paquete y reiniciar con Ctrl+D. No subir solo el cargador. MQTT Dash sigue conectándose a192.168.4.1:1883. Se conservan puente13/33/27/32, TRIG25/ECHO26 y batería34 con divisor100kΩ/22kΩ. Consultar MEMORIA.md para diagnóstico.

Los archivos de la raíz son las fuentes modulares para editar. Para usar esas fuentes en la placa se requieren main.py, navigation.py, battery.py, control.py, mqtt_control.py y mqtt_config.py. Ejecutar build_firmware.py en el PC para regenerar la versión unificada tras modificar las fuentes; no ejecutar el generador en el ESP32.

## Conectar el teléfono

1. Conectar el teléfono al WiFi **MEOWGUARD**, contraseña **meowguard32**. Aceptar permanecer conectado aunque Android indique que no hay Internet.
2. En MQTT Dash crear o editar la conexión:

| Campo | Valor |
|---|---|
| Name | MeowGuard |
| Address | **192.168.4.1** |
| Port | **1883** |
| Client-ID | mqttdash-705e4af9 |
| Usuario / contraseña MQTT | vacíos |
| TLS / SSL | desactivado |
| Protocolo | MQTT 3.1.1 |
| Keep alive | 10 segundos |
| Clean session | activado |
| Last Will | desactivado |
| QoS de publicación | **0** |
| Retain de comandos | **desactivado** |

El ESP32 actúa como broker MQTT local básico, escuchando en su interfaz AP; no hace falta Internet, otro servidor ni instalar umqtt. Se puede conservar la página en http://192.168.4.1/ y MQTT Dash a la vez. El control es para clientes conectados al AP protegido por contraseña; el broker local no añade autenticación MQTT ni cifrado TLS. No es un broker general con persistencia, QoS1/2 o Last Will.

La dirección pública correcta indicada anteriormente es **test.mosquitto.org**, con dos letras t en mosquitto. Esa dirección corresponde a otro servidor, no al ESP32. No se utiliza en esta implementación local. Conectarse únicamente al AP no proporciona acceso a ese servidor público.

## Botones de movimiento

Publicar texto en el topic **meowguard/705e4af9/cmd**, con QoS0 y Retain desactivado:

| Botón | Texto a publicar |
|---|---|
| Adelante | f |
| Atrás | b |
| Izquierda | l |
| Derecha | r |
| PARADA | stop |
| Automático | auto |
| Manual detenido | manual |

Los botones manuales requieren renovar la orden antes de **650 ms**. Si MQTT Dash permite repetición mientras se pulsa, usar 180–200 ms y publicar `stop` al soltar. Si solo publica una vez, cada pulsación mueve el vehículo durante un máximo de 650 ms: no se mantiene indefinidamente. La página web ya renueva las órdenes mientras se mantiene pulsado.

`auto` inicia navegación autónoma sin necesidad de repetir el comando: obstáculo a 20 cm, una reversa inicial limitada a 3 segundos hasta 50 cm, parada y giro por tramos. Antes de girar elige una dirección y la conserva si hay una redetección rápida: retoma el giro sin repetir la reversa inicial. Libera esa elección tras 1500 ms de avance ordenado con lecturas medidas de al menos 50 cm. Cada ronda admite 16 tramos. Al primer límite hace una reversa corta de hasta650ms, que termina antes si mide50cm o hay ausencia de eco confirmada, y cambia de sentido; si ya hay50cm, pasa directamente a la pausa/giro contrario. Al segundo límite intenta un avance corto de hasta600ms con umbral temporal de10cm y vuelve a girar; al tercero queda detenido. El avance corto solo se hace con distancia medida y se interrumpe si llega a10cm o menos. Fuera de esa aproximación, el umbral normal sigue en20cm. Se mantiene el avance lento tras confirmar ausencia de eco en la navegación habitual, pero la falta de eco no libera la dirección elegida. `stop` o `manual` detienen e interrumpen la recuperación; la desconexión **detectada** de un cliente MQTT también detiene el control que estuviera a cargo de MQTT. Una pérdida de radio silenciosa puede tardar hasta el timeout de keepalive en detectarse (con keepalive10, aproximadamente15s); los comandos manuales expiran independientemente a los650ms. El automático iniciado desde la página continúa aunque se desconecte un cliente MQTT ajeno.

Web y MQTT usan el mismo controlador. La última orden de movimiento o modo recibida toma el control; los cambios de potencia afectan a ambos. Usar un solo cliente MQTT de control: al desconectarse cualquier sesión MQTT se detiene el control cuyo origen actual sea MQTT. Las órdenes retenidas no se ejecutan y no se almacenan sesiones para reproducir movimientos al reconectar.

## Barra de potencia

Si la reversa inicial agota sus3s sin alcanzar50cm, el automático entra en `reverse_wait` y permanece detenido. Una lectura válida posterior de50cm o más permite retomar el giro elegido sin reiniciar el modo; la ausencia de eco confirmada también permite continuar según la política configurada. Lecturas inválidas o cercanas mantienen la espera sin reiniciar la reversa. Los fallos reales de lectura durante una reversa y el agotamiento de todas las rondas de recuperación siguen requiriendo revisión. Para liberar un bloqueo de una versión anterior desde MQTT Dash, publicar `manual` y luego `auto`; desde la web se puede reactivar Automático.

La página incluye una barra de **0 a 100**, valor inicial **55**. En MQTT Dash usar un control numérico o de rango que publique un entero (por ejemplo `55`) en:

**meowguard/705e4af9/power/set**

Para recibir el valor vigente, suscribirse a **meowguard/705e4af9/power**. No publicar en ese topic de estado. El valor aparece sincronizado en la página tras su siguiente consulta.

En manual el número es el porcentaje dePWM solicitado y el ultrasónico es solo informativo: no bloquea por objetos ni reduce potencia al perder el eco. En automático ajusta el avance y escala proporcionalmente precaución, reversa y giro respecto al perfil base: a potencia60, avance60/precaución45/reversa50/giro75. Se limita siempre a100. En automático, con ausencia de eco el avance se reduce. Valor0 detiene y cambia a manual; subirlo después no vuelve a poner en marcha el carrito sin una nueva orden. Dado el reinicio observado por alimentación, empezar con55 y comprobar el sistema antes de aumentarlo: la barra no regula ni estabiliza el voltaje de la batería.

También se acepta JSON en el topic de comandos:

```json
{"cmd":"f","power":55}
```

## Lecturas

| Topic | Contenido |
|---|---|
| meowguard/705e4af9/status | JSON: modo, potencia, origen, movimiento, sensores, batería y errores |
| meowguard/705e4af9/power | Potencia vigente, entero |
| meowguard/705e4af9/front | Distancia frontal en cm o null cuando no hay distancia medida |
| meowguard/705e4af9/battery | Voltaje del pack o null cuando no hay lectura utilizable |

Los mensajes se publican cada500ms para los topics a los que el cliente esté suscrito. Para un monitor de pruebas se admite la suscripción `meowguard/705e4af9/#`. El porcentaje orientativo de batería está dentro de status → battery → percent, y solo se muestra tras estar detenido al menos2s.

## Validación

Para diagnosticar un avance que no funciona, la página muestra la orden recibida, la salida configurada, el motivo de parada y elPWM solicitado a cadaGPIO. Son valores ordenados por el programa, no mediciones de voltaje ni confirmación de que el motor gira. En avance manual a55% deben aparecer13=55%,33=0%,27=55%,32=0%, independientemente del ultrasónico. Para comprobarlo desde la página, mantener pulsado Adelante en manual. Una orden manual vencida sí detiene; los obstáculos o fallos del frontal solo afectan al automático. Si se solicitaPWM correcto y físicamente no avanza, revisar señal en el puente, GND común y alimentación bajo carga; el estado del software por sí solo no demuestra una avería del ESP32.

Ejecutar en PC: `python build_firmware.py` y después `python -m unittest -v`. Hay pruebas de navegación, batería, potencia, vencimiento de órdenes, parada por desconexión, integración con el main modular y unificado, y sesiones MQTT3.1.1 reales sobre TCP local (CONNECT/SUBSCRIBE/PUBLISH/PING/UNSUBSCRIBE/DISCONNECT). No se ha verificado aún con la placa física ni con una instalación real de MQTT Dash.

Referencias: [MQTT3.1.1](https://docs.oasis-open.org/mqtt/mqtt/v3.1.1/os/mqtt-v3.1.1-os.html), [asyncio de MicroPython](https://docs.micropython.org/en/v1.25.0/library/asyncio.html), [servidor público Mosquitto](https://test.mosquitto.org/).
