# Consumidor de controles web

Ejecutar `python -u -m servidor.firebase_commands` desde este repositorio. Usa la `.env` existente y las credenciales privadas configuradas. No requiere Cloud Functions desplegadas.

El flujo normal escucha `moto_sos/solicitudes_comando/{uid}/{uuid}`. Valida Auth, cuenta activa, permiso `enviar_comandos` o admin, valores, vencimiento y prealerta. Reclama cada UUID mediante transacción, aplica un límite de 30/minuto y conserva las rutas existentes `moto_sos/comandos/{buzzer,vibrador,ventilador,cancelar}` como cadenas ON/OFF.

La web crea directamente la solicitud propia mediante el SDK RTDB y `serverTimestamp`; no escribe `comandos`, resultados, ACK ni auditoría. Las reglas sólo permiten crear un UUID pendiente, inmutable y con vigencia máxima de 20 segundos. Este transporte evita depender de las Functions que la auditoría encontró en 404 y no activa servicios de pago.

Los tópicos se conservan: `motosos/buzzer/cmd`, `motosos/vibrador/cmd`, `motosos/ventilador/cmd` y `motosos/cancelar/cmd`. Se publica con QoS 1 y `retain=False`. `PUBLICADO_MQTT` en la solicitud significa PUBACK del broker, no ejecución del ESP32. Los fallos devuelven código y mensaje; no se reintentan automáticamente comandos vencidos o indeterminados.

El firmware `3.0.0-ack-gps` responde en `motosos/actuadores/estado`. El Bridge conserva `RECIBIDO_ESP32`, `EJECUTADO` o `RECHAZADO` en `moto_sos/actuadores_estado`. La ejecución confirma lógica/lectura de GPIO; no confirma sonido, movimiento, RPM ni corriente física. ON y OFF del ventilador mantienen un override manual de 60 segundos para evitar que el control térmico deshaga la orden en el siguiente ciclo.

El protocolo ON/OFF no lleva UUID: los reportes del casco se muestran fechados y separados de la solicitud, sin inferir correlación por valor ni por tiempo. El TTL protege el despacho RTDB; no garantiza expiración ni deduplicación de una orden que ya entró a MQTT.

El latido del consumidor se publica cada cinco segundos en `moto_sos/configuracion/control_bridge`. El arranque no pone todo en OFF ni reproduce cadenas persistidas. El listener antiguo de cadenas solo se habilita con `MOTOSOS_LEGACY_COMMANDS=1`; no hace falta para la web actual.

`servidor.mqtt_bridge` actualiza también los estados recibidos en `motosos/alerta` y `motosos/emergencia/confirmada`. Esto permite que la UI distinga la prealerta y su cancelación sin depender del proceso de Telegram/IA. Las funciones de `emergency_notifier` se conservan.

Observador pasivo:

```powershell
.\.venv\Scripts\python.exe -m servidor.diagnostico_control --segundos 60
```

Pruebas sin servicios externos:

```powershell
.\.venv\Scripts\python.exe -m unittest tests.test_firebase_commands tests.test_command_requests tests.test_mqtt_bridge
```

Las reglas RTDB se validaron en Emulator Suite y la integración de ../HAL/Bridge con pruebas unitarias. No se publicaron órdenes reales en esta intervención y no se confirmó actuación física. El informe completo está en [`arquitectura.md`](arquitectura.md).
