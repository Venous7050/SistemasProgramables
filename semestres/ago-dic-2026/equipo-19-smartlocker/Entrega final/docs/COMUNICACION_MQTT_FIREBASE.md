# Comunicación entre ESP32, WROVER y Firebase

## Flujo de comunicación

Ambos firmwares usan el broker `broker.hivemq.com` y el prefijo MQTT `smartlocker/equipo_7_esp32_6b29c81d`. Este segmento es el identificador técnico que ya está configurado en los dispositivos; el equipo académico de este proyecto es el Equipo 19.

| Mensaje | Emisor → receptor | Resultado |
|---|---|---|
| `/foto` = `1` | ESP32 S1 → ESP32-WROVER-E | Captura una imagen y registra el acceso en Firebase. |
| `/rostro` = `1` | ESP32 S1 → ESP32-WROVER-E y servidor IA | La WROVER prepara una captura en `/foto_ia`; el servidor la descarga por HTTP y evalúa el rostro. |
| `/cmd` = `1` | Servidor IA → ESP32 S1 | El S1 abre el locker y solicita el registro del acceso mediante `/foto` = `1`. |
| `/rostro` = `0` | ESP32 S1 → WROVER y servidor IA | Desactiva el modo de reconocimiento. |

El ESP32 S1 publica y escucha los tópicos definidos en `firmware/configuracion.py`. La WROVER escucha `/foto` y `/rostro` en `firmware/cam/main.py`; el servidor Python escucha `/rostro` y publica `/cmd`.

## Requisitos de red

- Los dos ESP32 y el servidor Python deben tener acceso al broker MQTT. Para la ruta HTTP de la foto IA, el PC y la WROVER también deben poder comunicarse dentro de la red local.
- `servidor/ia/reconocer.py` contiene `CAM_URL`. Su IP debe coincidir con la IP que imprime la WROVER al iniciar (`WiFi OK`). Si cambia la IP, actualiza `CAM_URL` antes de ejecutar el reconocedor.
- El firmware de la WROVER requiere Internet para sincronizar NTP y enviar los registros a Realtime Database.

## Firebase

La WROVER envía un `POST` REST no autenticado a `/accesos.json` con los campos `hora`, `formato`, `ancho`, `alto`, `foto` y `metodo`. Firebase asigna un identificador al registro. Las reglas vigentes validan `hora` y `foto` en cada hijo `/accesos/{id}`; el panel conserva lectura y borrado bajo autenticación anónima. El detalle está en `firebase/esquema.md` y `firebase/reglas.json`.
