# Estructura del firmware por dispositivo

Esta carpeta sigue la jerarquía de la guía del proyecto. El equipo utiliza dos placas ESP32 con programas distintos:

| Ruta | Dispositivo | Contenido / función |
|---|---|---|
| `main.py` | ESP32 S1 (primer ESP32) | Control principal del locker: teclado, estados, sensores, lógica del cierre y mensajes MQTT. |
| `configuracion.py` | ESP32 S1 | Pines GPIO, Wi-Fi, broker, tópicos y tiempos de operación. |
| `hal/actuadores.py` | ESP32 S1 | Lectura del teclado y control del buzzer, relevador y solenoide. |
| `hal/sensores.py` | ESP32 S1 | Lectura de DHT11, HC-SR04 y LDR. |
| `hal/mqtt_cliente.py` | ESP32 S1 | Conexión MQTT, suscripción a `/cmd` y publicación de telemetría. |
| `hal/Descargador.py` | ESP32 S1 | Conexión Wi-Fi e instalación manual de `umqtt.simple` si hace falta. |
| `cam/main.py` | ESP32-WROVER-E (ESP32-CAM) | Captura de imágenes, endpoint HTTP `/foto_ia`, escucha MQTT y envío de registros a Firebase. |

Carga `main.py`, `configuracion.py` y la carpeta completa `hal/` en la ESP32 S1. Carga `cam/main.py` en la ESP32-WROVER-E. La carpeta `servidor/` contiene el programa Python que consulta la cámara y realiza el reconocimiento facial; no es firmware de ninguna placa.
