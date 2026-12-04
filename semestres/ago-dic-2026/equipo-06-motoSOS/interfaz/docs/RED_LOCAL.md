# MotoSOS en la misma WiFi del casco

Alcance elegido: usar la PC como servidor dentro de la red WiFi del casco. No se requiere acceso desde datos móviles o Internet público. El casco no está disponible para pruebas físicas en esta fase.

## Preparado y comprobable sin el casco

- `npm run build:lan` genera `.lan-dist`, separado del build habitual. API y fotografías usan el mismo origen HTTPS de la página, sin fijar `localhost` en el teléfono.
- `npm run lan:check` muestra IP privadas de la PC y preparación del build/certificado/destino API. No escanea la red, identifica el casco, contacta Firebase, instala certificados ni envía órdenes.
- `npm run lan:start` sirve el build por HTTPS. Por defecto escucha solo `127.0.0.1`; después se elige la IP privada que tenga esta PC al conectarse a la WiFi del casco. No escucha en todas las interfaces ni modifica Firewall/router.
- El gateway sirve únicamente el build público. No publica claves, `.env`, sourcemaps, carpetas ni fotografías sin autorización. Los errores de API nunca se sustituyen por el HTML de la aplicación. Si no hay backend configurado devuelve `503` y los controles permanecen bloqueados.
- El backend administrativo continúa en loopback. El gateway solo puede dirigir API/evidencia a un destino fijo de loopback; conserva Bearer y origen y no guarda respuestas privadas en caché.
- La cámara tiene rutas propias `/camera/v1/capabilities` y `/camera/v1/snapshot`, con autorización vigente `ver_camara`, y no depende de `MOTOSOS_LAN_API_TARGET`. `MOTOSOS_BRIDGE_PATH` selecciona el `.env` del Bridge; sólo allí se configura `CAMERA_BASE_URL`. El navegador usa `VITE_CAMERA_GATEWAY_URL=same-origin`, actualiza un fotograma por segundo por HTTPS y reintenta con espera creciente. La IP privada del celular no se incorpora al bundle.
- `MOTOSOS_EVIDENCE_DIR` permite leer fotografías desde una carpeta privada de esta PC en lugar de Cloud Storage. El backend comprueba actividad y permiso en cada descarga, valida tamaño/ruta y evita archivos enlazados fuera de la carpeta. No se publica la carpeta como archivos estáticos.

El lector local de fotos está preparado; **todavía falta adaptar el productor de evidencias de Bridge** para guardar un JPEG por evento y registrar sus metadatos. No se crearon fotografías, incidentes ni usuarios en Firebase real. No se reemplazó silenciosamente el pipeline actual.

## Lo que aún no se ha comprobado

El código base del ESP32 usa modo estación (`network.STA_IF`), es decir, se conecta a una WiFi existente. Su configuración base apunta a un broker público por el puerto 1883. Esto describe los archivos inspeccionados y no demuestra qué firmware está instalado actualmente en el casco. No se modificó Bridge ni firmware.

Todavía hay que confirmar si la WiFi tendrá salida a Internet. **Red local no significa funcionamiento sin Internet**: el login y la sincronización actuales dependen de Firebase. Si la red no tiene Internet, hay que definir otra arquitectura para autenticación y datos; no se habilita acceso sin validación como alternativa automática. Los mapas externos también necesitan conexión.

La dirección de WiFi detectada hoy pertenece a la red actual de la PC. Puede cambiar cuando se conecte a la del casco; no se ha identificado una IP del casco. Conviene reservar la IP de la PC en el router cuando se prepare el piloto.

## Probar lo que ya está listo

En PowerShell:

```powershell
Set-Location C:\Users\amart\Documents\MotoSOS_Web
$taskNodeDir = Join-Path $PWD '.tools\node-v26.13.0-win-x64'
if (Test-Path $taskNodeDir) { $env:PATH = "$taskNodeDir;$env:PATH" }
npm run test:lan
npm run build:lan
npm run lan:check
```

Estas pruebas usan certificados efímeros, un backend ficticio de loopback y archivos JPEG sintéticos en carpetas temporales. No necesitan casco, Firebase desplegado, cuenta de servicio, broker MQTT ni tarjeta de pago. OpenSSL genera el certificado de la prueba; en este Windows se usa el incluido en Git y en Linux el disponible en PATH.

La prueba TLS acepta exclusivamente su certificado sintético. La aplicación real no desactiva validación de certificados. Un navegador o teléfono debe confiar en el certificado real para completar la validación de HTTPS/PWA.

## Cuando esté disponible la red del casco

1. Conectar PC y teléfono a esa WiFi y ejecutar `lan:check`. Confirmar acceso a Internet sin compartir la contraseña WiFi.
2. Elegir la IP privada de la PC y preparar un certificado para esa IP, confiable en cada dispositivo. Por ejemplo, [mkcert](https://github.com/FiloSottile/mkcert) permite certificados de desarrollo locales. No se instaló una CA ni se cambió el almacén de confianza del sistema en esta fase.
3. Si hace falta, copiar `.env.lan.example` a `.env.lan` sin sobrescribir una configuración existente. Ajustar `MOTOSOS_LAN_HOST` a la IP detectada, el puerto y las rutas del certificado/clave. Ese archivo y el build LAN están ignorados por Git.
4. Ejecutar `npm run lan:start`. La URL tendrá la forma `https://IP-DE-LA-PC:8443`. La IP debe ser de esta PC, no la IP del ESP32. Si Windows solicita permitir conexiones, limitar el permiso a la red privada; no abrir puertos en el router.
5. Después de revisar y aprobar los cambios del entorno real, arrancar el backend en loopback con la identidad Admin privada ya existente. Configurar `MOTOSOS_ALLOWED_ORIGINS` con la URL HTTPS exacta del gateway y `MOTOSOS_LAN_API_TARGET=http://127.0.0.1:15002`. Nunca poner la cuenta de servicio en `.env.lan`, el frontend o `.lan-dist`.
6. Para fotos locales, configurar `MOTOSOS_EVIDENCE_DIR` **en el entorno del backend**, con una carpeta privada. Cada evento autorizado se asocia a `<eventId>.jpg` en esa carpeta y a metadatos `foto_storage.estado=GUARDADO`, `foto_storage.ruta=moto_sos/evidencias/<eventId>.jpg`. La adaptación del productor sigue pendiente; no se deben inventar metadatos productivos para aparentar una captura.
7. Preparar MQTT privado con usuarios, TLS y permisos, y el cambio de Bridge/ESP32 por separado. Validar primero con cliente de ensayo; probar actuadores con el casco solo cuando esté disponible y la prueba física esté autorizada.

Ejemplo de `.env.lan` después de elegir IP/certificado, sin secretos:

```dotenv
MOTOSOS_LAN_HOST=192.168.1.10
MOTOSOS_LAN_PORT=8443
MOTOSOS_LAN_TLS_CERT=.tools/lan-tls/motosos.pem
MOTOSOS_LAN_TLS_KEY=.tools/lan-tls/motosos-key.pem
MOTOSOS_LAN_API_TARGET=http://127.0.0.1:15002
```

La IP es solo un ejemplo. El diagnóstico se limita a comprobar los archivos y su configuración; no confirma confianza del certificado en otro dispositivo ni identifica un casco conectado.

## Límites de esta fase

No se han iniciado servicios contra Firebase real, migrado reglas/vistas, instalado Mosquitto, cambiado el broker, instalado certificados de confianza ni ejecutado pruebas físicas. La integración completa UI → backend → Firebase → Python → MQTT/ESP32 permanece pendiente de la migración coordinada y del equipo real. Este avance cubre el gateway LAN y la lectura privada local, no la actuación del casco ni la captura/streaming de cámara.

Las reglas y el backend confiable siguen siendo necesarios aunque todos los dispositivos estén en la misma WiFi. Los pendientes A01/A02/A03/A04/A06/A07/A12/A22 no se cierran por haber preparado este modo LAN. El soporte de varios cascos permanece fuera del piloto actual.

## Validación de esta fase

El 1 de noviembre de 2026 se comprobaron:

| Comando                   | Resultado                                                                                                                                       |
| ------------------------- | ----------------------------------------------------------------------------------------------------------------------------------------------- |
| `npm run test:lan`        | 16 pruebas aprobadas: transporte HTTPS/mismo origen, configuración de interfaz privada, proxy, límites, archivos privados y fotografías locales |
| `npm test`                | 56 aprobadas y 12 de reglas omitidas porque los emuladores no estaban activos; no se presentan como aprobadas en esta pasada                    |
| `npm run lint`            | Cero errores y warnings                                                                                                                         |
| `npm run functions:build` | Aprobado; conserva adaptador Cloud Storage por defecto y usa carpeta privada únicamente con `MOTOSOS_EVIDENCE_DIR` explícito                    |
| `npm run build:lan`       | TypeScript y build aprobados, precache de 55 entradas (~619 KiB), salida separada `.lan-dist`                                                   |
| `npm run lan:check`       | Build detectado; certificado/clave y backend real aún sin configurar, hardware no comprobado                                                    |

La prueba del gateway usa un servidor HTTPS real en loopback con certificado efímero y un backend ficticio. Comprueba Bearer/origen, rechazo de Host ajeno, `503` ante caída, límites de cuerpo y ausencia de caché privada. No sustituye la prueba del certificado en un teléfono conectado a la red del casco. Las pruebas de fotografías verifican rechazo de escapes/enlaces fuera de la carpeta, formato/tamaño y permiso revocado antes de leer el disco.

No se repitió la matriz completa E2E/PWA de la fase anterior en esta intervención de LAN. Los resultados anteriores se conservan en la documentación de auditoría. [Resultados de esta fase e integridad](red-local/RESULTADOS.json).

Referencias: [HTTPS de Node.js](https://nodejs.org/api/https.html), [contextos seguros del navegador](https://developer.mozilla.org/en-US/docs/Web/Security/Defenses/Secure_Contexts), [mkcert](https://github.com/FiloSottile/mkcert).
