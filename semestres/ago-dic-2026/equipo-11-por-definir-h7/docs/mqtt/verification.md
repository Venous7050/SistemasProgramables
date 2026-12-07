# Verificación de la implementación MQTT

Fecha: **4 de noviembre de 2026**. Evidencia ejecutada en el host de desarrollo,
con CPython 3.13, Paho 2.1.0 y Mosquitto 2.0.21. **No se ejecutó sobre ESP32 ni
actuadores/sensores físicos.**

## Resultado

| Conjunto | Resultado |
|---|---:|
| Regresión original de firmware/HAL | 122 aprobadas |
| Nuevas pruebas unitarias de firmware | 60 aprobadas |
| Total de pruebas unitarias de firmware | **182 aprobadas** |
| Pruebas unitarias del servidor | **15 aprobadas** |
| Integración con Mosquitto real y HAL dobles | **6 aprobadas** |
| Total | **203 aprobadas, sin omisiones** |

La dependencia Paho se instaló en un entorno temporal de pruebas. Los tests
unitarios del firmware sólo usan la biblioteca estándar. Se verificó la sintaxis
de los archivos Python y `git diff --check` sin errores. La guía de reproducción
usa `.venv` como nombre local a elección del desarrollador.

## Cobertura del contrato

| Criterio | Evidencia local |
|---|---|
| A-01 | Sesiones distintas, usuarios y ACL reales, SUBACK, reconexión y resuscripción tras reinicio de Mosquitto |
| A-02 | Serialización/frescura de ultrasónicos e IMU y ritmos de publicación separados en unitarias; transporte de IMU inválida en integración. Tres sensores físicos pendientes |
| A-03 | Intento fallido publica null y marca actual, no reutiliza el éxito anterior; un ultrasónico que falla al inicializar no impide al otro medir |
| A-04 | Conversión g → m/s² una sola vez; gyro sin reescalado y muestra HAL sin mutaciones |
| A-05 | Dos PWM distintos comprobados en dobles HAL; rechazo de capacidad sin verificación. Cableado/controlador pendientes |
| A-06 | Deadline por orden, reemplazo de velocidades/plazo y timeout HAL de respaldo; cortes lógicos observados a través del broker |
| A-07 | ON/OFF, máximo 5000 ms, busy, interbloqueo cerrado por defecto y vencimiento local |
| A-08 | Sin bypass: servo no construido y rechazo not_calibrated. Con bypass manual posterior: ángulo/OFF y posición unknown, documentados aparte |
| A-09 | Duplicados QoS1 sin repetición ni renovación; ID activo sigue protegido al salir del historial acotado |
| A-10 | Tipos estrictos, bool separado, rangos, no finitos, UTF-8/JSON inválidos, límites y ninguna actuación ante rechazo |
| A-11 | WiFi doble caído y cierre del broker real producen corte local; al reconectar no se reanuda. El corte por WiFi doble se comprueba dentro de una actualización del host, <100 ms; no es medición de la ESP32 |
| A-12 | Mosquitto real publica offline por LWT al cerrar inesperadamente el socket del firmware |
| A-13 | Validación, UTC de recepción, ACK fuera de orden, duplicate sin regresión, entrada de comandos y parámetros QoS/retain |
| A-14 | Las 122 pruebas existentes siguen aprobadas junto a las extensiones |

También se comprobaron escritura parcial y recepción fragmentada, límites de
paquete, negociación y timeout de PUBACK/PINGRESP. El cliente del firmware no
bloquea el ciclo esperando esos ACK. Una orden almacenada con retain se recibe
como retenida al resuscribir y se descarta sin actuación. El servidor crea otra
instancia Paho tras perder enlace para descartar pendientes de la sesión anterior.

## Límites de la evidencia

La integración usa un broker efímero en localhost y credenciales temporales de
prueba. Sus salidas lógicas son dobles explícitos; no representan movimiento,
caudal ni posición física y no se publican como telemetría del prototipo.
Las pruebas no validan el cliente dentro del intérprete MicroPython/puerto ESP32.

Siguen pendientes las condiciones físicas listadas en los contratos: señales
PWM independientes, estado eléctrico durante arranque/reinicio, puente H, relé y
alimentación de bomba, interbloqueos reales, identificación/escalas de IMU,
rangos ultrasónicos y latencia máxima del ciclo/pérdida de enlace en la placa.
Los cortes dependen de que el intérprete y las HAL continúen ejecutándose.

Los actuadores y permisos remotos están habilitados por solicitud posterior
del usuario. El servo tiene bypass manual para ángulos nominales, con pulsos
apagados al arrancar; sus posiciones semánticas siguen sin calibrar. GPS
queda reservado, sin HAL ni coordenadas simuladas. La guía de arranque explica
qué configurar después de validar el montaje.


## Corrección de compatibilidad y reconexión

Las capturas de la integración física mostraron `'bytearray' object doesn't
support item deletion`. Se reemplazó el borrado de porciones del buffer por la
conservación del sufijo. Se añadieron pruebas con un buffer que rechaza borrados,
negociación fragmentada y paquetes consecutivos con un remanente incompleto.

La reconexión WiFi ahora tiene un solo intento en curso, plazo de 15 segundos,
cancelación y pausa de 2 segundos, con diagnóstico separado de MQTT. Se verifican
intento interno previo, fallos, wrap de ticks, inicio de MQTT tras obtener IP y
parada de actuadores mientras se espera red. El timeout MQTT identifica su fase.

Las 174 pruebas de firmware incluyen las 122 originales. Para la regresión de
la composición local se fijó `config.MQTT_ENABLED=False` **sólo en memoria durante
el test**, sin modificar la configuración del usuario ni desactivar las pruebas
que habilitan MQTT explícitamente. Las pruebas específicas de cliente, runtime
y reconexión WiFi también pasan con la configuración local MQTT habilitada.
La integración con el broker real se ejecuta de nuevo tras las correcciones.


## Habilitación manual de actuadores y servo sin calibrar

Ocho pruebas nuevas del firmware cubren composición con/sin bypass, arranque sin
pulsos, ángulos nominales y release/reaplicación usando la HAL Servo real con PWM
de prueba, duplicados, rechazo de valores inválidos, retirada de permisos,
fallo PWM y corte de los demás actuadores. También se comprueba que los comandos
pendientes durante el cierre no puedan reactivar el servo.

Tres pruebas nuevas del servidor cubren validación de ángulos/OFF, estado lógico
sin posición física inventada y entrada de consola. La sexta integración con
Mosquitto comprueba ángulo → ACK/estado → OFF, pérdida de enlace y reconexión sin
reactivar el servo. Todos los actuadores de integración son dobles sin GPIO.

La regresión completa de 182 pruebas de firmware se ejecutó con los flags de
componentes y permisos desactivados **sólo en memoria**, de forma que las 122
pruebas originales conservan su perfil local. Las pruebas del bypass activan
explícitamente sus permisos y usan PWM de prueba. El archivo de configuración
local conserva la habilitación solicitada. No se enviaron órdenes al hardware.
Ver [modo manual y mensajes](manual_actuators.md).

El ejecutor `python3 firmware/tests/run_unit.py` reproduce ese perfil aislado y
restaura los valores en memoria al terminar; no modifica `config.py`.
