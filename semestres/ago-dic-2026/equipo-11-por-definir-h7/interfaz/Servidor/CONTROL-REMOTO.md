# Control de motores, bomba y servomotor

Las vistas PC y Movil usan el servidor Node.js del puerto 8081. Abrir un HTML
con doble clic no conecta los actuadores.

1. Abrir la vista Control y pulsar **Usar controles**. Esto obtiene el control
   de esa pantalla y solicita apagar ambos actuadores para consultar su estado.
2. Pulsar **Habilitar** en los motores deseados. Habilitar prepara el mando;
   el motor gira cuando se mantiene el mando **Potencia** hacia arriba.
3. Soltar Potencia envía cero a ambos motores. La potencia máxima inicia en 30 %
   y puede ajustarse con la barra. Dirección reduce la potencia del motor del
   lado al que se quiere girar; necesita avance y control independiente.
4. **Activar 3 s** enciende la bomba durante un ciclo limitado por la ESP32.
   **Apagar** permite interrumpirlo.
5. En **Servomotor**, elige un ángulo de 0° a 180° y pulsa **Mover a X°**.
   Deslizar el selector por sí solo no envía órdenes. **Liberar servo** apaga
   su señal PWM. El número confirmado es un objetivo, no una medición del giro.
   El montaje aún no tiene posiciones calibradas; evita objetivos que fuercen
   mecánicamente el mecanismo.
6. **Detener todo** apaga bomba y motores, libera el servo y cede el control.
   Escape también solicita esa parada.

Solo una pantalla puede controlar a la vez. Liberar el control, cambiar de
vista, ocultar/cerrar la página o perder el foco solicita la parada. Ante pérdida
de comunicación el permiso del servidor vence en dos segundos y la ESP32 limita
cada orden de propulsión a 900 ms. Una reconexión no reanuda el movimiento.
Al tomar el control se envía también una orden de liberar el servo para consultar
el estado actual sin moverlo a un ángulo por defecto.

El firmware actual acepta avance de 0 a 100 %; no admite porcentajes negativos
en su protocolo MQTT. Se mantiene ese contrato. La bomba conserva sus límites
locales. Los estados Encendida/En marcha proceden de state/actuators de la ESP32;
enviar una orden o recibir accepted no equivale a confirmar que se aplicó.
La confirmación informa la salida ordenada por el firmware, no mide corriente
ni verifica físicamente el giro del motor, el caudal de la bomba o el ángulo real
del servo.

## Configuración

- Firmware: `MOTOR_INDEPENDENT_PWM_VERIFIED = True` solo después de comprobar
  físicamente cada canal. Se conservan GPIO, frecuencias, plazos y permisos locales.
- Servidor `.env`: `NAUTILUS_MOTOR_INDEPENDENT_PWM=true`, conforme a esa capacidad.
  Si no está habilitado, las dos selecciones de motor actúan juntas.

Las credenciales MQTT y Firebase permanecen únicamente en el servidor.
Los mensajes web de control requieren el mismo origen HTTP de la interfaz.
El servidor está pensado para la red local del proyecto.

## Contrato de comunicación

WebSocket `/ws/telemetria`: la sesión recibe `control-session` con su identificador.
Las peticiones contienen `type: "control"`, `requestId` y `action`:
`claim`, `heartbeat`, `release`, `stop`, `propulsion`, `pump` o `servo`.
El servidor publica QoS 1, sin retención, en
`nautilus/v1/<deviceId>/command/propulsion`, `command/pump` o `command/servo` con
`schema: 1`, un `command_id` nuevo y los valores admitidos por el firmware.
Para el servo envía `angle_deg` entero de 0 a 180, o `enabled: false` para
liberar PWM. No envía posición `open`/`closed` porque esas posiciones no están
calibradas en el firmware.
Relaciona los ACK de `<deviceId>/ack` con la petición original. El ACK del broker
no se presenta como confirmación del actuador. Al perder MQTT se destruye el
cliente y sus órdenes pendientes antes de crear una conexión nueva.

Prueba de la lógica: `node --test tests/control-bridge.test.js` desde Servidor.
Las pruebas de integración se ejecutaron con Mosquitto aislado y un dispositivo
simulado: no activan el barco real.
