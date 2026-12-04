
# Firebase Realtime Database — MEOWGUARD

## Archivo para subir

Para una placa que presenta MemoryError, extraer **MEOWGUARD_firmware_ligero.zip**, editar WIFI_SSID/WIFI_PASSWORD al principio de su main.py y copiar TODOS sus archivos .py e index.html al ESP32. Su cargador necesita app.py y los módulos incluidos; no subir solo main.py. Reiniciar con Ctrl+D. Se conserva Firebase, web, MQTT y el control de motores. Ver **MEMORIA.md**. El unificado anterior queda como formato de compatibilidad y puede requerir más memoria al cargarlo.

Al principio del archivo editar:

```python
WIFI_SSID = 'NOMBRE_DE_TU_RED_WIFI'
WIFI_PASSWORD = 'CONTRASEÑA_DE_TU_WIFI'
FIREBASE_URL = 'https://meowguard-e1e06-default-rtdb.firebaseio.com/'
FIREBASE_AUTH_TOKEN = ''
```

Usar un WiFi compatible con la placa, normalmente2.4GHz en el ESP32 clásico, con acceso a Internet. El AP **MEOWGUARD** (contraseña meowguard32) sigue disponible para la página y MQTT Dash. El ESP32 usa AP+STA; el AP no actúa como router de Internet para el teléfono. Si no se configuran las credenciales, Firebase queda esperando configuración y los controles locales siguen funcionando.

La URL suministrada ya está configurada. Si las reglas requieren autenticación, colocar un token válido de Firebase en `FIREBASE_AUTH_TOKEN`. No se modifican las reglas ni se conceden accesos públicos desde el firmware. Un token de Firebase Authentication expira: hay que renovarlo; esta versión no implementa inicio de sesión ni renovación de tokens. Los errores HTTP401/403 se muestran en la consola y en la página. Los fallos de conexiónWiFi, como Internal State Error, se gestionan antes de hacerREST: se esperan15s entre intentos fallidos, se permite completar la conexión en curso y el hilo deFirebase se reserva solo después de obtener unaIP. El paquete ligero prepara WiFi antes de importar la aplicación para reducir la presión de memoria durante el inicio de la radio.

## Pines y navegación

Se conserva el cableado que veníamos usando, en lugar de los pines antiguos del ejemplo pegado:

| Función | GPIO |
|---|---|
| Entradas del puente H, en orden | 13, 33, 27, 32 |
| Ultrasonido TRIG / ECHO | 25 / 26 |
| Batería con divisor100kΩ/22kΩ | 34 |

No se vuelven a habilitar los sensores infrarrojos retirados. El patrón del puente H se conserva: no se usan las combinaciones de cuatro señales activadas del ejemplo, porque las cuatro entradas controlan los sentidos de dos canales.

El umbral normal de colisión del automático ahora es **20cm**. La separación para terminar la reversa sigue siendo50cm y el umbral especial del avance corto de recuperación sigue en10cm. El modo manual, incluido el que llega desde Firebase, mantiene el ultrasónico como información y conserva PARADA y vencimiento de órdenes a650ms.

## Telemetría

Se hace PATCH de **sensores.json** cada1500ms aproximadamente, cuando hay Internet y los permisos lo permiten. La red puede aumentar ese intervalo. Los valores son lecturas y estados reales disponibles, no datos simulados.

```json
{
  "ultrasonico": {
    "distancia_cm": 58.2,
    "lectura": "measured",
    "listo": true
  },
  "infrarrojos": {"habilitados": false},
  "bateria": {
    "voltaje": 7.8,
    "porcentaje": null,
    "estado": "under_load"
  },
  "vehiculo": {
    "modo": "manual",
    "potencia": 55,
    "salida": "detenido",
    "estado": "manual",
    "motivo": "Detenido",
    "umbral_colision_cm": 20,
    "umbral_activo_cm": null
  },
  "actualizado_ms": {".sv": "timestamp"}
}
```

Este JSON ilustra el formato. El servidor convierte `.sv: timestamp` a su hora en milisegundos. Firebase elimina las propiedades con valor null: cuando no haya eco puede no existir distancia_cm; el campo lectura indica por qué. El porcentaje de batería es orientativo y solo se estima detenido. No se publican contraseñas ni tokens.

## Órdenes de motores

El firmware consulta **actuadores/motores.json**, incluyendo el campo **direccion** del ejemplo. Esperar a ver **Firebase: Conectado** y después cambiar la orden en la base. Formato recomendado:

```json
{
  "actuadores": {
    "motores": {
      "direccion": "adelante",
      "potencia": 55,
      "id": 1
    }
  }
}
```

Direcciones aceptadas: `adelante`, `atras` o `atrás`, `izquierda`, `derecha`, `detenido`, `manual`, `automatico` o `automático`. También se admiten f/b/l/r/s/stop/auto. Potencia es opcional y va de0 a100; id es opcional, pero permite repetir una misma dirección incrementándolo.

Para detener:

```json
{"direccion": "detenido", "id": 2}
```

Para iniciar la navegación autónoma:

```json
{"direccion": "automatico", "potencia": 55, "id": 3}
```

También se admite actualizar solo **actuadores/motores/direccion** como una cadena, por ejemplo `"adelante"`. No reemplazar el resto de la base para enviar una orden; modificar ese nodo desde la consola o la aplicación.

### Semántica de las órdenes

- Al encender o reconectar, la primera lectura establece una referencia y **no ejecuta una orden de movimiento ya almacenada**. Cambiar la dirección o el id después de que Firebase figure conectado.
- Una dirección sin cambios no se ejecuta repetidamente al consultar la base. Evita que una orden vieja vuelva a poner en marcha el carrito después de pulsar PARADA desde la página.
- Cada orden manual dura como máximo650ms. Para movimiento continuo, publicar actualizaciones con id nuevo antes de que venza ese intervalo; la latencia de Internet puede causar pausas. No es un sustituto de una conexión local de baja latencia. El botón de la página ya renueva su orden cada180ms.
- Opcionalmente incluir `timestamp_ms`, hora Unix en milisegundos del emisor. Se rechazan órdenes con más de2000ms de antigüedad y horas excesivamente futuras; no se convierten automáticamente en movimientos.
- Una orden automática nueva inicia navegación hasta detenerla o perder la conexión detectada con Firebase. Las consultas repetidas de la misma orden no reinician la maniobra.
- La última orden nueva de web, MQTT o Firebase toma el control. Los cambios de potencia se aplican mediante el mismo controlador.
- Si Firebase o el WiFi fallan, se detiene el movimiento cuyo origen sea Firebase. El control local por web/MQTT continúa si estaba al mando. La desconexión no se detecta instantáneamente: las órdenes manuales vencen a650ms, mientras que la parada del automático depende del fallo de red detectado.

`FIREBASE_READ_COMMANDS = False` deja solo telemetría, sin leer órdenes. `FIREBASE_ENABLED = False` desactiva toda la integración.

## Implementación y verificación

Las peticiones HTTPS, DNS, verificaciónTLS y sincronización de hora se hacen en un hilo de red. Ese hilo no accede aGPIO ni escribe motores. El bucle principal recibe órdenes y publica una instantánea de estado mediante bloqueos breves, sin mantener un bloqueo durante la espera de red. Cada socket tiene timeout; se prueban hasta cuatro direcciones devueltas por DNS. El polling base es250ms más la duración de las peticiones; la telemetría se intenta cada1500ms.

Se requiere una compilación de MicroPython para ESP32 con `_thread` y `ssl.SSLContext`. MicroPython documenta `_thread` como experimental: probar esta combinación en la placa real. El certificado del servidor se verifica con GTSRootR1 incluido en el archivo. Si el reloj está sin ajustar se intenta NTP usando ntptime; si no se puede ajustar, Firebase muestra error y el control local sigue funcionando. No se desactiva la verificaciónTLS para ocultar errores.

Se verificó una lectura real de esta base desde el PC usando el cliente HTTPS del firmware y su CA. No se hicieron escrituras de prueba en la base real ni se ejecutaron motores desde Firebase. Las pruebas locales cubren payloads, comandos, permisos HTTP, respuestas normales/chunked, órdenes antiguas, desconexión, separación del hilo y los main modular/unificado. Queda pendiente la prueba con las credenciales del WiFi y la placa.

Fuentes: [Firebase REST](https://firebase.google.com/docs/database/rest/save-data), [autenticación REST](https://firebase.google.com/docs/database/rest/auth), [TLS de MicroPython](https://docs.micropython.org/en/latest/library/ssl.html), [hilos de MicroPython](https://docs.micropython.org/en/latest/library/_thread.html).
