# Cloud Firestore — SafeDrop IA

## Actualización vigente

Las colecciones históricas de telemetría siguen activas. `visitas_v4_ensayo` y `evidencias_v4_ensayo` conservan sus nombres por compatibilidad y también reciben registros integrados. Los documentos de visita incorporan `qr_autorizado_v50`, `actuacion` y, por foto, `resultado_qr_v50` y `actuacion_v50`. Las evidencias contienen JPEG como bytes, `visita_id`, hora y tamaño. `entregas` agrega `visita_id`, `asociacion_visita` (incluido VINCULO_CONTROLADOR_V5) y, cuando corresponde, cancelación de bloqueo. La imagen de QR autorizado se guarda solo localmente en la carpeta privada, no se sube a Firestore. Una imagen con QR no decodificado puede mostrarlo visualmente. No publicar pases, credenciales ni fotografías privadas.

## Esquema histórico V3–V4

Esquema obtenido de `servidor/monitor_firebase_v3.py` y del dashboard. Proyecto de pruebas safedrop-19a51, base (default). Las colecciones se encuentran en la raíz.

| Ruta | Campos |
|---|---|
| estado_actual/sensores | pir, ldr, distancia_cm, peso_g, edad_lecturas_s, lecturas_completas, equipo, fecha_pc, fecha |
| sensores/{id} | Mismos campos, historial nominal cada 60 s |
| estado_actual/dispositivos | rele, seguro_ordenado, camara, mqtt_conectado, equipo, fecha |
| eventos_ia/{id} | estado, personas, confianzas_pct, tiempo_ia_s o motivo de error, fecha_pc, fecha, equipo |
| autorizaciones/{id} | estado (AUTORIZADO/RECHAZADO/SIN_QR), fecha_pc, fecha, equipo |
| entregas/{id} | estado, fecha_pc, peso_total_g, peso_base_g, peso_paquete_estimado_g, fuente_peso, seguro_ordenado, cierre_fisico_verificado, equipo, fecha; fecha_bloqueo_pc al ordenar bloqueo |

Los campos pueden ser nulos cuando falta una lectura vigente. `fecha_pc` es fecha del servidor local UTC; `fecha` usa SERVER_TIMESTAMP. Un mismo documento de entrega se actualiza al ordenar el bloqueo; no se verifica electrónicamente la posición de la puerta. No se guardan códigos QR ni imágenes en Firestore. MQTT QoS 0 y cola volátil no garantizan persistencia completa.

## Acceso

[reglas.json](reglas.json) documenta la política de referencia y [firestore.rules](firestore.rules) contiene reglas restrictivas de ejemplo. No son una exportación de las reglas activas ni se han desplegado desde este repositorio. El acceso del servidor usa Firebase Admin SDK y credenciales fuera del repositorio. El dashboard consulta por medio del servidor local, no del SDK cliente. No publicar la clave ni abrir reglas para permitir lecturas públicas.

### Comprobación visual de reglas en Firebase Console — 9 de diciembre de 2026

El 9 de diciembre de 2026, el equipo aportó una captura de Firebase Console de la base (default). La comparación visual confirmó que el contenido mostrado coincide con firestore.rules, excepto los comentarios de identificación: rules_version = '2', coincidencia recursiva de documentos y allow read, write: if false;. La captura no muestra la fecha de publicación ni identifica de forma independiente la versión activa; no se realizó un despliegue ni una consulta autenticada de la versión publicada. 

Para repetir la verificación del estado publicado, en Firebase Console, seleccionar el proyecto SafeDrop y la base Cloud Firestore (default), abrir la pestaña Reglas y comparar el contenido **publicado** con [firestore.rules](firestore.rules). Deben coincidir la versión 2 y la regla recursiva que deniega lecturas y escrituras de clientes (`allow read, write: if false;`). No confundir cambios sin publicar con reglas activas. Si hay diferencias, revisar con el responsable del proyecto antes de publicar; no se realizaron cambios en la consola durante esta revisión. Registrar fecha y evidencia sin credenciales. La confirmación no puede inferirse de que el dashboard funcione: Admin SDK usa IAM y no está sujeto a estas reglas de cliente. Referencia: [Firebase — administrar reglas](https://firebase.google.com/docs/rules/manage-deploy?hl=es).

## Ensayo V4 opcional (no cambia V3)

`visitas_v4_ensayo/{id}`: inicio, estado, fotos (metadatos), cantidad_imagenes, equipo, ensayo.
`evidencias_v4_ensayo/{id}`: visita_id, hora, jpeg (bytes, maximo 100 KiB), bytes, equipo, ensayo.
La subida requiere consentimiento y seleccion explicita de sesion. No se guardan imagenes con QR reconocido. Galeria local en puerto 8082. Ver `docs/evidencias_firebase_v4.md`. No se desplegaron reglas ni se escribieron datos reales.

El ensayo de QR agrega `resultado_qr_ensayo` por foto y `qr_autorizado_ensayo` por visita. No almacena el valor del QR ni afecta autorizaciones V3. Dashboard V3 en puerto local 8083.

## Identificación de los archivos de configuración

`reglas.json` — Proyecto: SafeDrop IA, equipo 09. Objetivo: documentar la política restrictiva de referencia de Firestore. Integrantes: Alan Medina Rivas (23240426) y Víctor Hugo Ojeda Cabrera (23240390). Se conserva como JSON válido, sin comentarios ni cambios de esquema.
