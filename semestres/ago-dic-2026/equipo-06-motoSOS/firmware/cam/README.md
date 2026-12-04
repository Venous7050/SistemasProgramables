# Cámara del prototipo

La ESP32-CAM propuesta inicialmente fue sustituida, con autorización académica, por la cámara IP de un teléfono celular. No hay una ESP32-CAM instalada ni código ficticio para ella.

El teléfono y el servidor deben tener conectividad entre sí. El único origen se configura en `MotoSOS_Bridge/.env` con `CAMERA_BASE_URL=http://HOST_DEL_CELULAR:PUERTO`. Se derivan `/shot.jpg` para foto y `/video` para MJPEG. `servidor.configuracion.obtener_urls_camara()` relee el archivo en cada captura. Las variables antiguas `CAMERA_SNAPSHOT_URL` y `CAMERA_STREAM_URL` sólo se usan si falta la base.

Cambiar de IP requiere editar sólo `CAMERA_BASE_URL`, o usar un hostname estable que resuelva la red. No hay descubrimiento automático de una IP desconocida ni forma de superar por software el aislamiento entre redes. Una pérdida temporal de conexión se recupera al intentar la siguiente captura; no se reutiliza un socket de video roto.

`servidor.emergency_notifier` descarga o captura la fotografía con `requests` y OpenCV. Después, `servidor.ia.vision_ia` ejecuta YOLOv8 para describir objetos visibles y EasyOCR para proponer posibles matrículas. Las matrículas se guardan como **candidatas no verificadas** y ninguna detección implica que el objeto participó en el accidente.

Las imágenes se conservan en `evidencias/`, carpeta privada excluida de Git. Cloud Storage es opcional. El aviso de texto por Telegram se intenta antes de capturar o analizar la fotografía, por lo que YOLO y EasyOCR no retrasan ese primer aviso.

## Diagnóstico sin alertas

```powershell
.\.venv\Scripts\python.exe -m servidor.diagnostico_camara --yolo
# Sólo comprueba instalación/pesos de YOLO con una imagen sintética:
.\.venv\Scripts\python.exe -m servidor.diagnostico_camara --solo-yolo
```

La primera prueba exige recibir tres fotogramas y capturar una foto usando la misma función de emergencias. Nunca inicia MQTT ni envía Telegram ni escribe Firebase. Si no llega un fotograma real, YOLO se informa como pendiente, no como aprobado para la cámara.

## Visualización HTTPS

MotoSOS Web utiliza `VITE_CAMERA_GATEWAY_URL=same-origin` y el gateway LAN existente. El servidor lee el mismo `.env` del Bridge, verifica token revocado, cuenta/versión/permisos y `ver_camara` antes de leer la cámara. Las rutas privadas `/camera/v1/capabilities` y `/camera/v1/snapshot` se sirven mediante HTTPS, sin URL del teléfono ni tokens en parámetros y con `Cache-Control: private, no-store`.

El visor muestra aproximadamente un fotograma por segundo, no una reproducción MJPEG de alta frecuencia. Reintenta con espera creciente de 2 a 15 segundos; elimina la imagen al fallar para no mostrar un fotograma viejo como actual. Al volver la cámara o editar su origen central, el siguiente intento usa la nueva dirección.

Desde `MotoSOS_Web`:

```powershell
npm run functions:build
npm run build:lan
npm run lan:check
npm run lan:start
```

`MOTOSOS_BRIDGE_PATH` en `.env.lan` selecciona la carpeta del Bridge sin duplicar su IP. El certificado y la clave deben existir en las rutas `MOTOSOS_LAN_TLS_CERT`/`MOTOSOS_LAN_TLS_KEY`, incluir el hostname/IP elegido y tener confianza en el navegador. No se instalaron certificados ni se modificó la confianza del sistema. Para esta cámara no hace falta arrancar ni exponer el backend administrativo ni desplegar Functions; `functions:build` compila la autorización compartida que el gateway usa localmente.

## Limitaciones

- El teléfono debe permanecer encendido, con la aplicación de cámara IP activa y una dirección alcanzable.
- Cambios de IP, aislamiento entre clientes Wi-Fi, pérdida de señal o permisos del sistema pueden impedir la captura.
- La calidad, orientación, movimiento y luz afectan YOLO y OCR.
- Las URL sin HTTPS exponen la imagen dentro de la red; deben usarse sólo en una red de laboratorio controlada.
