# Control remoto MotoSOS

> Actualización 2026-11-04: los controles ya no dependen de `sendDeviceCommand` ni de `getServiceStatus`. Esas Functions devolvían 404 en el entorno auditado. La admisión activa usa una creación autenticada y acotada en RTDB; Python revalida antes de MQTT.

## Flujo RTDB vigente

```text
UI autenticada
  -> RTDB Rules: identidad, UUID, permiso, forma y TTL
  -> moto_sos/solicitudes_comando/{uid}/{uuid}
  -> Python: servidor.firebase_commands / ProcesadorSolicitudes
  -> RTDB: moto_sos/comandos/{nombre} = ON/OFF
  -> MQTT: motosos/{nombre}/cmd (QoS 1, retain=false)
  -> RTDB: resultado PUBLICADO_MQTT en la solicitud
  -> ESP32: RECIBIDO_ESP32 / EJECUTADO / RECHAZADO
  -> mqtt_bridge -> moto_sos/actuadores_estado -> UI
```

El navegador sólo puede crear su propia solicitud `PENDIENTE` con `serverTimestamp`, vencimiento de 15 segundos, UUID, comando y valor válidos. No puede escribir la intención reflejada en `comandos`, resultados, ACK ni auditoría. El Bridge usa Admin SDK y vuelve a validar Auth, perfil, permiso, vigencia, prealerta y límite de 30/minuto. La UI bloquea si el Bridge/MQTT o la telemetría ESP32 no tienen señal reciente.

Esta decisión conserva RTDB y evita activar Functions o facturación, pero no implementa una cuota transaccional antes de la escritura. La cuota final sigue en Python. Tampoco corrige el broker público: A03 permanece pendiente hasta migrar TLS/identidades/ACL. No se probaron actuadores físicos.

## Contrato conservado

| Control    | Ruta RTDB de intención         | Tópico MQTT              | Valores                                       |
| ---------- | ------------------------------ | ------------------------ | --------------------------------------------- |
| Buzzer     | `moto_sos/comandos/buzzer`     | `motosos/buzzer/cmd`     | `ON`, `OFF`                                   |
| Vibrador   | `moto_sos/comandos/vibrador`   | `motosos/vibrador/cmd`   | `ON`, `OFF`                                   |
| Ventilador | `moto_sos/comandos/ventilador` | `motosos/ventilador/cmd` | `ON`, `OFF` (override 60 s, luego automático) |
| Cancelar   | `moto_sos/comandos/cancelar`   | `motosos/cancelar/cmd`   | `ON`, un solo uso                             |

Una solicitud contiene `timestamp` del servidor, `expira_en` fijo, `comando`, `valor` y `estado=PENDIENTE`. Las reglas permiten exclusivamente su creación por el mismo UID y Python revalida el contrato y la vigencia antes de publicar. Las reglas y Python rechazan cancelar una emergencia confirmada o una prealerta antigua.

Python reclama cada UUID mediante transacción. Valida la cuenta con Auth Admin, su perfil, permisos, formato, vencimiento y límite de 30 solicitudes/minuto por UID. Revalida justo antes de enviar. Una solicitud repetida o que quedó `PROCESANDO` por un corte no se publica automáticamente otra vez. Una solicitud vencida se rechaza; la fecha fija también impide que el SDK guarde un ON desconectado y lo acepte minutos después.

## Arranque

Con el entorno `.venv` de `MotoSOS_Bridge` y su `.env` existente configurados:

```powershell
npm run dev:local
```

Levanta Vite, el consumidor de comandos y el puente de telemetría. Si la web y la telemetría ya están ejecutándose, inicia solo el consumidor:

```powershell
npm run bridge:controls
```

`MOTOSOS_BRIDGE_PATH` permite cambiar la ruta del repositorio Python. Las credenciales se leen únicamente desde el entorno privado del Bridge. No se copian al frontend.

`servidor.mqtt_bridge` escucha sensores y también `motosos/alerta` y `motosos/emergencia/confirmada`. Actualiza prealerta, falsa alarma y emergencia confirmada sin depender de Telegram o de IA. El proceso `emergency_notifier` conserva su función de evidencias/notificaciones y se administra por separado.

## Estados visibles

- `Enviando solicitud`: esperando aceptación del servidor, no escritura optimista local.
- `PENDIENTE`: Firebase aceptó la solicitud; espera al Bridge.
- `PROCESANDO`: el Bridge la reclamó y está verificando/publicando.
- `PUBLICADO_MQTT`: se recibió PUBACK del broker con QoS 1.
- `EXPIRADO`, `RECHAZADO`, `ERROR`: no se confirmó la publicación; la UI explica la causa.

`PUBLICADO_MQTT` no demuestra ejecución física. El firmware `3.0.0-ack-gps` publica `RECIBIDO_ESP32`, `EJECUTADO` o `RECHAZADO` en `motosos/actuadores/estado`. `EJECUTADO` confirma lógica y lectura de salida GPIO, no sonido, vibración, RPM o corriente. La UI indica por separado Firebase, Bridge/MQTT, telemetría ESP32 y ACK. Durante una alerta la seguridad puede rechazar controles manuales.

Los ACK no llevan UUID y describen el instante del comando, no un estado físico permanente. Se muestran fechados y separados del resultado de la solicitud. Una coincidencia de valor/tiempo no acredita correlación; el protocolo v2 con deduplicación y vencimiento en la ESP32 sigue pendiente.

## Diagnóstico

Cada solicitud muestra su UUID. En Python se imprime `[CONTROL <uuid>]`, la transición de estado y el tópico. En desarrollo, el navegador imprime `[MotoSOS controles]` con UUID, comando y transición. No imprime tokens ni contraseñas.

Para observar mensajes sin enviar órdenes:

```powershell
# Ejecutar desde MotoSOS_Bridge
.\.venv\Scripts\python.exe -m servidor.diagnostico_control --segundos 60
```

El consumidor de solicitudes es el modo normal. `MOTOSOS_LEGACY_COMMANDS=1` habilita adicionalmente el listener antiguo de cadenas para clientes administrativos anteriores. No es necesario para la web actual. El arranque no reinicia las órdenes persistidas ni reproduce su snapshot inicial.

## Verificación histórica anterior al 4 de noviembre

- Se probaron desde la página real los seis clics ON/OFF de buzzer, vibrador y ventilador contra el Firebase existente. Python devolvió `PUBLICADO_MQTT`, el contrato de cadenas quedó correcto y un suscriptor independiente recibió los seis mensajes en los tópicos de producción con `retain=false`. Las últimas solicitudes de los tres actuadores quedaron en OFF.
- La cancelación se probó desde la misma UI con RTDB Emulator y tópicos MQTT aislados. La solicitud ON llegó al broker; una emergencia confirmada bloqueó el botón. No se alteró la telemetría productiva para provocar una prealerta ficticia.
- Las reglas cubren permisos, suplantación de UID, resultados falsificados, valores/fechas inválidos y cancelación fuera de una prealerta vigente.
- Las pruebas Python cubren los cuatro contratos, duplicados, expiración, permisos, límite de frecuencia, fallo MQTT y reinicio después de un envío indeterminado.

La actuación física del casco sigue requiriendo que el ESP32 esté encendido, conectado al mismo broker y con el firmware previsto. Durante la validación no había telemetría reciente; no se afirmó ejecución física.

## Verificación de esta integración, 4 de noviembre

50 pruebas Python, 70 pruebas web, 11 pruebas de reglas RTDB en el puerto aislado 29000, lint y builds web/Functions aprobados. Los comandos se probaron con GPIO/MQTT simulados; no se enviaron órdenes productivas ni Telegram. Las comprobaciones HTTP sin autenticación de `getServiceStatus` y `sendDeviceCommand` devolvieron 404. El firmware y las reglas nuevas todavía requieren despliegue coordinado y pruebas físicas.

## Corrección de `Invalid token in path`

La captura del usuario mostraba conexiones vigentes pero error al solicitar `Buzzer: OFF`. Se reprodujo exactamente con Firebase SDK 13.1.0 y un RTDB Emulator aislado: `get(ref(database, '.info/serverTimeOffset'))` enviaba una consulta de una ruta local del SDK al servidor, que respondía `Invalid token in path`. Fallaba antes de crear la solicitud; no era un token de inicio de sesión vencido.

Se sustituyó esa lectura por `onValue(..., { onlyOnce: true })`, manteniendo UUID, permisos, `serverTimestamp` y TTL. Este uso sigue el [ejemplo oficial de Firebase para desfase de reloj](https://firebase.google.com/docs/database/web/offline-capabilities#clock_skew).

La nueva prueba `tests/firebase/command-transport.test.ts` usa el SDK y reglas reales en un proyecto `demo-`, sin simular las funciones de RTDB. Comprueba tanto el error de la implementación anterior como el registro correcto de una solicitud OFF con la corregida. Se aprobaron 13 pruebas con el emulador y 76 pruebas web sin emuladores, además de lint y builds web/LAN. No se publicó ninguna orden en MQTT ni se accionó el casco. Recargar la página carga la corrección del frontend; este cambio no necesita reiniciar Python ni modificar ../HAL/reglas.
