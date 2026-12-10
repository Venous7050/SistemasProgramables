# Actuadores habilitados y bypass manual del servo

Cambio solicitado por el usuario después de los contratos documentales 0.2.
La configuración local habilita `MOTORS_ENABLED`, `MOTOR_REMOTE_AUTHORIZED`,
`PUMP_ENABLED`, `PUMP_REMOTE_AUTHORIZED`, `SERVO_ENABLED`,
`SERVO_REMOTE_AUTHORIZED` y `SERVO_CALIBRATION_BYPASS`.

Este modo permite pruebas manuales sin calibrar el servo. Los ángulos de apertura,
cierre e inicio permanecen en `None`; no se inventan posiciones del mecanismo.
Arrancar o reconectar no envía un ángulo. El permiso de bomba es manual y no
certifica que existan interbloqueos eléctricos o de nivel.

## Aplicar a la placa

Con la aplicación detenida, copiar `firmware/config.py`, `firmware/core/` y
`firmware/hal/` al dispositivo, conservando las carpetas. No sobrescribir
`secrets.py`. Reiniciar la ESP32 y reiniciar también la consola Python con el
código actualizado del servidor. Las modificaciones locales no actualizan por
sí mismas los archivos de la ESP32.

En `nautilus>`:

```text
propulsion 30 30 500
stop
pump on 1000
pump off
servo 90
servo 60
servo off
```

Los ángulos 0..180 son objetivos nominales convertidos por la HAL a su rango de
pulsos configurado, no mediciones físicas ni topes calibrados. `servo off` quita
pulsos sin cerrar la HAL: una nueva orden numérica puede activarlos otra vez.
Quitar pulsos puede liberar el torque de retención. `servo open` y `servo closed`
siguen recibiendo `not_calibrated` porque no se asignaron posiciones semánticas.

Motor conserva plazos de 100–1000 ms, bomba de 100–5000 ms. Porcentajes de motor
diferentes siguen requiriendo verificar y habilitar `MOTOR_INDEPENDENT_PWM_VERIFIED`.
El servo sostiene el pulso solicitado hasta `servo off`, fallo, desconexión o
cierre. La desconexión quita pulsos sin ordenar otra posición; la reconexión no
reanuda el último ángulo. Deduplicación, validación de tipos/rangos y cortes de
motor/bomba siguen activos. No se ejecutan órdenes de prueba automáticamente.

## Extensión manual de los mensajes de servo

Esta extensión optativa del modo de pruebas usa el tópico reservado existente
`nautilus/v1/{device_id}/command/servo`, QoS 1 sin retención. Se actualizan firmware
y servidor juntos; el receptor anterior que exigía `servo.available:false` no
acepta estados de servo activo. El contrato original 0.2 documenta servo
reservado: este modo solicitado es una excepción explícita a esa restricción,
no evidencia de calibración ni de validación física.

Mover al objetivo nominal:

```json
{"schema":1,"command_id":"servo-test-1","angle_deg":90}
```

Quitar pulsos:

```json
{"schema":1,"command_id":"servo-test-2","enabled":false}
```

Sólo se admite un campo de control. `angle_deg` exige número finito, no booleano,
en 0..180 y dentro del rango configurado de la HAL. `enabled` sólo admite `false`.
Se emite `accepted`/`applied` al ordenar un ángulo y `accepted`/`completed` al
quitar pulsos. `applied` confirma la salida lógica, no el movimiento del eje.

Con HAL inicializada y permiso habilitado, el estado de servo es:

```json
{"available":true,"position":"unknown","calibrated":false,"target_angle_deg":90,"pwm_enabled":true}
```

Después de `servo off`, `pwm_enabled` es `false`; el objetivo se conserva como
historial, sin inferir posición física. La disponibilidad cae si falla la HAL o
se retira la autorización. Para retirar este bypass, poner
`SERVO_CALIBRATION_BYPASS=False` y reiniciar: vuelve el rechazo `not_calibrated`
y la composición remota deja de construir la HAL del servo.
