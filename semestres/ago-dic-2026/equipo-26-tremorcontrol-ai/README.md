# Cuchara estabilizadora — Equipo 26 (antes TremorControl AI)

![Estado](https://img.shields.io/badge/estado-Entrega%20final-green)
![Semestre](https://img.shields.io/badge/semestre-ago--dic--2026-blue)

**Materia:** Sistemas Programables — ISC TecNM León

| Nombre | Matrícula | Rol | GitHub |
|---|---|---|---|
| Jorge Juan Antonio Flores Rodríguez | 23241113 | IA, servidor, firmware e integración | @Jorge843 |
| Brandon Imanol Ramírez López | 23241111 | Conexiones, implementación de hardware e integración | — |

## Descripción general

Cuchara estabilizadora es un prototipo académico de estabilización de cuchara. Detecta la inclinación del mango mediante un MPU-6050 y controla dos servomotores para compensar movimientos en X/Y. Integra identificación facial, autorización manual, monitoreo web y registro de datos en Firebase. No es un dispositivo médico; cualquier aplicación clínica constituye trabajo futuro.

## Arquitectura del sistema

![Arquitectura del Sprint 3](hardware/arquitectura_sprint3.svg)

La ESP32-CAM adquiere las lecturas del MPU y las transmite a la ESP32 DevKit por UART a 115200 baudios. La DevKit ejecuta el control local y comunica la telemetría al servidor Python por USB serial. La cámara entrega imágenes RGB565 convertidas a JPEG por HTTP sobre Wi-Fi; se cierra antes de habilitar la estabilización. El servidor ejecuta OpenCV, sirve el tablero web y guarda datos en Firebase Realtime Database.

### MQTT y Mosquitto

No se utiliza MQTT Dash ni Mosquitto en la implementación reportada. La ruta crítica de estabilización usa UART y no requiere un broker. El monitoreo, la cámara y el histórico se atienden mediante USB serial, HTTP y Firebase. Véase la [justificación técnica](docs/JUSTIFICACION_UART.md). La docente aceptó UART como excepción de diseño; no se presenta MQTT como implementado.

## Hardware y HAL

El [índice de la HAL](HAL/README.md) enlaza las implementaciones por sprint en `firmware/`. La jerarquía funcional se completa con `servidor/` e `interfaz/`.

| Componente | Placa | GPIO / interfaz | Cantidad |
|---|---|---|---|
| ESP32 DevKit V1 | Control | USB / UART2 | 1 |
| ESP32-CAM | Adquisición y cámara | Wi-Fi / UART | 1 |
| MPU-6050 | ESP32-CAM | SDA 13 / SCL 14; I2C 0x68 | 1 |
| UART | ESP32-CAM → ESP32 DevKit | U0T (GPIO1) → RX2 (GPIO16), 115200 baudios; GND común | 1 |
| UART2 TX | ESP32 DevKit | GPIO17 configurado; retorno no requerido para lecturas | 1 |
| SG90 X | ESP32 DevKit | PWM GPIO14 | 1 |
| SG90 Y | ESP32 DevKit | PWM GPIO13 | 1 |
| HC-SR04 | ESP32 DevKit | TRIG 27 / ECHO 26 | 1 |
| PIR | ESP32 DevKit | GPIO25 | 1 |
| Buzzer | ESP32 DevKit | PWM GPIO23 | 1 |
| LED rojo / verde | ESP32 DevKit | GPIO18 / GPIO19 | 2 señales |

No se usa el indicador azul en el Sprint 3. Los parámetros de control y conexiones corresponden a la configuración reportada; mantener la alimentación y límites mecánicos probados. El equipo confirma que concluyó la sustitución del soporte de cartón por MDF, instaló una tapa para ocultar la electrónica y cuenta con evidencia del montaje final. Las fotografías de pruebas previas se conservan como registro histórico. Ambas placas reciben alimentación USB y los servos se alimentan desde la red de alimentación de las placas, según el equipo. El equipo confirmó la verificación física de las resistencias. Sus valores nominales y el pin y voltaje de alimentación de los servos no quedaron registrados; se requieren para reproducir el montaje. No alimentar los servos desde un GPIO. Véanse el [mapa de conexiones de señal](hardware/conexiones_sprint3.svg) y el [esquemático de alimentación y protecciones](hardware/esquematico_final.svg).

## Evolución de los pines

El Sprint 1 es una prueba histórica de una sola ESP32: SDA GPIO32 y SCL GPIO33. Cuando se incorporó la segunda placa, el MPU-6050 pasó a la ESP32-CAM con SDA GPIO13 y SCL GPIO14. La ESP32 DevKit usa sus propios GPIO14 y GPIO13 para los servos X e Y, respectivamente. Los pines se repiten en placas distintas, no en un mismo microcontrolador. El TX físico confirmado de la CAM es U0T (GPIO1) hacia GPIO16 de la DevKit; ambos comparten GND.

## Software y firmware

- [Sprint 1: prueba X/Y](firmware/prueba_estabilizacion_xy.py).
- [Sprint 2: integración de placas](docs/SPRINT_2.md).
- [Sprint 3: integración funcional](docs/SPRINT_3.md).

Firmware Sprint 3 entregado por el equipo: [ESP32 DevKit](firmware/sprint_3/esp32_control.py) y [ESP32-CAM](firmware/sprint_3/esp32_cam.py). Se conservaron sus instrucciones y parámetros; únicamente se agregaron encabezados y se sustituyeron credenciales de Wi-Fi de la copia pública. La [interfaz web](interfaz/index.html) entregada por el equipo también está incorporada; se actualizó solo el nombre visible del proyecto. El [servidor Python](servidor/main.py) y sus módulos corresponden al ZIP del Sprint 3 proporcionado por el equipo. Los dos firmwares y la interfaz coinciden con esa entrega salvo encabezados, nombre y marcadores privados. Se comprobó sintaxis y HTTP local: 401 sin autorización y 200 para la interfaz y `/api/estado` con autorización. Las pruebas con hardware y Firebase requieren la configuración privada y los dispositivos. Configurar localmente las credenciales y los puertos, sin publicarlas.

### Puesta en marcha

1. Instalar dependencias desde `servidor/`: `pip install -r requirements.txt`. `mpremote` es una herramienta opcional de desarrollo para cargar firmware; no se usa para enviar `TC,ARM` y `TC,END`, que viajan mediante pyserial.
2. Cargar el firmware correspondiente en cada placa como `main.py` y calibrar el mango nivelado.
3. Crear `servidor/config.json` a partir del ejemplo; configurar URL y token de cámara, contraseña de administrador y credenciales mediante `GOOGLE_APPLICATION_CREDENTIALS`.
4. Desde `servidor/`, descargar los modelos con `python configurar_modelos.py` y ejecutar `python -u main.py`.
5. Abrir `http://127.0.0.1:8000`. No mantener otro programa abierto sobre COM6. Probar en banco, sin alimentos ni personas cerca de los servos.

## Inteligencia artificial

OpenCV con YuNet para detectar rostros y SFace para generar y comparar representaciones faciales. La aplicación solicita consentimiento antes del registro y guardado de fotografías en Firebase. La coincidencia facial permite autorizar una sesión; el usuario también puede autorizar manualmente desde el tablero. El umbral de similitud se configura en el servidor; no equivale a un porcentaje de certeza ni garantiza seguridad biométrica frente a suplantaciones.

## Firebase Realtime Database

Bajo `tremorcontrol/equipo26/` se organizan `estado_actual`, `lecturas`, `usuarios`, `capturas`, `eventos` e `historial_usuarios`. Se registra telemetría, autorización, estados y, con consentimiento, fotografías JPEG codificadas en Base64 e historial por persona. Los datos biométricos, fotografías de usuarios y claves privadas no se distribuyen con el repositorio.

Las fotografías JPEG se codifican como Base64 (no es cifrado). Se incluye una [política de denegación por defecto](servidor/database.rules.json) para los clientes directos: el servidor Admin SDK conserva sus permisos de cuenta de servicio. El equipo confirma que las reglas de seguridad de Firebase están activas. El tablero exige autorización de administrador; el reconocimiento facial no equivale a Firebase Authentication. No se declara un control por usuario individual sin implementar y verificar esa función.

## Demostración

El equipo reportó pruebas funcionales de estabilización, cámara, inteligencia artificial y Firebase el 9 de diciembre de 2026. Las [fotografías del prototipo](media/) y las [capturas protegidas de las pruebas](media/README.md) documentan el montaje, la electrónica y los ensayos. El [reporte técnico definitivo (PDF)](docs/Reporte_Cuchara_Estabilizadora.pdf) incluye el desarrollo, los problemas, las evidencias y las conclusiones grupal e individuales. La versión definitiva fue autorizada por el equipo y se publica como copia protegida. El [video demostrativo (E8)](https://www.youtube.com/watch?v=PGnnj_3bqhI) fue proporcionado por el equipo.

## Retos técnicos

- Interferencia temporal de captura de imágenes con la lectura inercial: se limita la cámara a la identificación previa a la sesión.
- Saturación y respuesta de los servos: se conservan los parámetros que el equipo validó.
- Puerto COM ocupado y telemetría ausente: conexión exclusiva del servidor y validación de mensajes seriales.
- Persistencia remota: separación de la escritura en nube del bucle de control; no se garantiza escritura en tiempo real sin conexión.

## Avance por sprints

Véase el [estado de entrega de los tres sprints](docs/ENTREGA_FINAL.md).

- [x] Sprint 1: HAL y firmware básico.
- [x] Sprint 2: integración de placas y comunicación UART.
- [x] Sprint 3: funcionamiento de IA y Firebase reportado por el equipo, con estabilización y tablero web.
- [x] Incorporar los dos firmwares del Sprint 3 entregados por el equipo.
- [x] Incorporar la interfaz web del Sprint 3.
- [x] Incorporar servidor Python del ZIP entregado, módulos de IA e historial y configuración de ejemplo; comprobación de sintaxis y HTTP local.
- [x] Evidencias fotográficas y capturas protegidas, esquemático exportado y reporte PDF definitivo.
- [x] PDF definitivo incorporado con enlace de video E8.
- [x] Verificación física de resistencias, confirmada por el equipo; valores nominales no registrados.
- [x] Reglas de Firebase activas, según confirmación del equipo.
- [x] Montaje final en MDF con tapa y evidencia final, según confirmación del equipo.
- [x] [Enlace al video demostrativo (E8)](https://www.youtube.com/watch?v=PGnnj_3bqhI).

**Estado: entrega documental lista para revisión docente.** La comprobación de sintaxis y HTTP local corresponde a la copia publicada; las pruebas físicas corresponden al equipo. Para reproducir el montaje deben consultarse los valores eléctricos no registrados y utilizar la configuración privada.

*Sistemas Programables · ISC TecNM León · ago-dic-2026*
