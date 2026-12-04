# Estructura del código por dispositivo

La entrega sigue las carpetas de la guía: `firmware/`, `servidor/`, `firebase/`, `hardware/`, `interfaz/` y `docs/`.

| Carpeta/archivo | Dispositivo/entorno | Contenido |
|---|---|---|
| `firmware/main.py`, `firmware/configuracion.py` | Primer ESP32, ESP32 S1 | Control principal, pines, red y tópicos. |
| `firmware/hal/` | ESP32 S1 | Sensores, actuadores, teclado, cliente MQTT y utilidad de conexión. |
| `firmware/cam/main.py` | ESP32-WROVER-E | Captura de cámara, servicio HTTP, MQTT y registro Firebase. |
| `servidor/ia/` | PC Windows | Reconocimiento facial con OpenCV, además de instrucciones para la referencia local. |
| `servidor/mqtt_bridge.py`, `servidor/requirements.txt` | PC Windows | Punto de entrada y dependencias del servidor. |
| `firebase/` | Realtime Database | Reglas y esquema de accesos. |
| `hardware/` | Hardware | HAL documentado y esquemático. |

## Carga y ejecución

1. Copia `firmware/main.py`, `firmware/configuracion.py` y la carpeta `firmware/hal/` a la ESP32 S1, manteniendo `hal/` como subcarpeta.
2. Carga `firmware/cam/main.py` en la ESP32-WROVER-E. Configura Wi-Fi en ambos firmwares.
3. En Windows, instala dependencias con `py -m pip install -r servidor/requirements.txt` y ejecuta `py servidor/mqtt_bridge.py`.
4. La fotografía de referencia no se incluye. Sigue `servidor/ia/permitidos/INSTRUCCIONES.txt` y coloca localmente `autorizado.jpg` en esa carpeta.

El PIN `2005` de `PIN_CORRECTO` en `firmware/configuracion.py` es ilustrativo y debe cambiarse antes de usar el locker en una aplicación real.
