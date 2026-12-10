# NAUTILUS — Equipo 11

![Estado](https://img.shields.io/badge/estado-validaci%C3%B3n_f%C3%ADsica_pendiente-yellow)
![Semestre](https://img.shields.io/badge/semestre-ago--dic--2026-blue)
![Materia](https://img.shields.io/badge/materia-Sistemas%20Programables-orange)

**Institución:** Tecnológico Nacional de México, Campus León
**Materia:** Sistemas Programables — Ingeniería en Sistemas Computacionales
**Periodo:** Agosto–diciembre de 2026
**Equipo:** 11
**Proyecto:** NAUTILUS-V6

## Integrantes y contribuciones

| Nombre | Matrícula | Rol / contribuciones reales | GitHub |
|---|---|---|---|
| Carla Navil González Valderrama | 23240474 | Interfaz / Firebase | a23182 |
| Fabián Torres Juárez | 23241003 | Firmware / Hardware  | FabToJu |
| Johan Yohed Campos Govea | 23240431 | Modelo IA / Documentación  | Yohed-AI |

> Completar matrículas, cuentas y roles antes de declarar las contribuciones individuales. No asignar responsabilidades sin confirmación del equipo.

## 1. Descripción general y objetivo

NAUTILUS-V6 es un sistema robótico para apoyar el monitoreo de condiciones acuáticas y la detección visual de posibles manchas de aceite. Integra una ESP32 con firmware MicroPython para sensores, actuadores y comunicación MQTT; un servidor Python con un modelo YOLO, y la interfaz MAREA para supervisión. La validación de extremo a extremo sobre el prototipo físico continúa pendiente de documentarse; el trabajo de laboratorio sobre la webcam AO3 y ESP32-S3 es una prueba de concepto separada, no una demostración de integración completa.

**Objetivo general:** adquirir lecturas físicas, comunicar telemetría por MQTT, permitir control supervisado de actuadores y visualizar, mediante MAREA, los datos y los resultados de detección de aceite.

## 2. Arquitectura del sistema

![Arquitectura de NAUTILUS](docs/arquitectura.jpg)

- **ESP32 / MicroPython:** HAL de sensores, motores, bomba, servo y MQTT.
- **Mosquitto / MQTT:** telemetría, comandos, estados y confirmaciones; el broker es un servicio externo.
- **Servidor Python:** puente MQTT y módulo de detección de aceite con YOLO.
- **MAREA:** interfaz PC/móvil con servicios Node.js.
- **Firebase:** integración prevista en la arquitectura; su operación real debe documentarse con evidencia.
- **Webcam AO3 + ESP32-S3:** se reportó una prueba experimental independiente de adquisición JPEG por USB/UVC y HTTP; **su integración con YOLO y MAREA no está verificada**.

### Tópicos MQTT

Base: `nautilus/v1/{device_id}/` (ver [contrato MQTT](docs/mqtt/contracts.md)).

| Tópico (sufijo) | Dirección | Función |
|---|---|---|
| `telemetry/ultrasonic/front` | ESP32 → broker | Distancia frontal |
| `telemetry/ultrasonic/tank` | ESP32 → broker | Distancia de tanque |
| `telemetry/imu` | ESP32 → broker | Aceleración y giroscopio |
| `telemetry/gps` | ESP32 → broker | Estado/fix GPS si está habilitado |
| `command/propulsion` | Broker → ESP32 | Control de motores |
| `command/pump` | Broker → ESP32 | Bomba |
| `command/servo` | Broker → ESP32 | Servo, sujeto a calibración y permisos |
| `ack` | ESP32 → broker | Confirmaciones de comandos |
| `state/actuators` | ESP32 → broker | Estados lógicos de actuadores |
| `status` | ESP32 → broker | Estado de conectividad |

**Nota:** los tópicos están definidos en el contrato; no equivalen a evidencia de mensajes recibidos desde hardware real.

## 3. Hardware

### Inventario y costos

| Componente | Tipo | Cantidad | Costo aprox. MXN |
|---|---|---:|---:|
| ESP32 del sistema de control | Microcontrolador | 1 | $200 |
| ESP32-S3 para pruebas de cámara | Microcontrolador USB Host | 1 | $389 |
| Webcam AO3 | Cámara USB | 1 | $507.44 |
| Relé y bomba | Actuación | 1 y 1 | $245 |
| Motores y controlador | Propulsión | 2 | $200 |
| Servomotor SG90 | Actuación | 1 | $40 |
| Sensores ultrasónicos, IMU, GPS y nivel óptico | Sensores | 4 | $500 |
| Carcasa, alimentación y conexiones | Montaje | 3 | $600 |
| **Total** | $2681.4 |

> Esta tabla describe componentes mencionados en el proyecto, no constituye inventario físico confirmado. Completar cantidades, precios y cumplimiento del presupuesto del curso a partir de facturas o del montaje real.

### Diagrama de conexiones

El esquema del proyecto se incorporará en `hardware/` como `.png` o `.pdf` **cuando se disponga del diagrama validado**. El pinout de referencia está en `docs/pinout.webp`.

![Pinout documentado](docs/pinout.webp)

### Tabla HAL / asignación de pines

| Componente | Interfaz | GPIO | Tópico / función |
|---|---|---:|---|
| Relé de bomba | Digital | 27 | `command/pump` |
| Motor izquierdo, avance / reversa | Control | 26 / 25 | `command/propulsion` |
| Motor derecho, avance / reversa | Control | 32 / 33 | `command/propulsion` |
| Servomotor SG90 | PWM | 18 | `command/servo` |
| Ultrasónico frontal: trigger / echo | Digital | 17 / 16 | `telemetry/ultrasonic/front` |
| Ultrasónico tanque: trigger / echo | Digital | 23 / 35 | `telemetry/ultrasonic/tank` |
| IMU: SDA / SCL | I2C | 22 / 21 | `telemetry/imu` |
| GPS: RX / TX | UART | 4 / 19 | `telemetry/gps` |
| Nivel óptico | ADC | 34 | Lectura de nivel según firmware |

**Conservar el mapa de GPIO de `firmware/config.py`**. No modificar ni energizar actuadores sin verificar protecciones y concordancia con el montaje. Rango y unidades válidas se detallan en las HAL y en [contratos MQTT](docs/mqtt/contracts.md); su calibración física está pendiente.

## 4. Software y firmware

Estructura entregada: `firmware/` (MicroPython), `servidor/` (Python + IA + MQTT), `interfaz/` (MAREA/Node.js), `docs/` (reporte y documentación), `hardware/` (esquemáticos y montaje), `media/` (fotografías y evidencias). No se presenta una carpeta `sprints/` como entregable.

### Servidor Python

```bash
python -m pip install -r servidor/requirements.txt
```

**Atención:** el `requirements.txt` revisado declara `paho-mqtt>=2.1,<3`. Las dependencias adicionales de la ruta YOLO/OpenCV deben validarse y declararse antes de considerar la instalación reproducible.

Para la terminal MQTT, consulta [guía MQTT](docs/mqtt/README.md) y `servidor/README.md`. Ejecución desde la raíz del proyecto una vez configurado el entorno y Mosquitto:

```bash
python servidor/mqtt_bridge.py
```

### Servidor Node.js / MAREA

```bash
cd interfaz/Servidor
npm install
npm start
```

La configuración de red y credenciales se prepara localmente sin publicar secretos. No confundir datos de demostración con datos reales recibidos por MQTT.

### Firmware MicroPython

El contenido de `firmware/` está diseñado para desplegarse en la ESP32 respetando la estructura `core/`, `hal/` y `lib/`. No sobrescribir dispositivos ni ejecutar actuadores sin respaldo y revisión eléctrica previa. Consultar [documentación MQTT](docs/mqtt/README.md).

## 5. Librerías y dependencias

| Entorno | Paquetes o módulos | Uso |
|---|---|---|
| MicroPython ESP32 | `network`, `machine`, `socket`, `select`, `json` | Red, GPIO y cliente MQTT propio |
| Python PC | `paho-mqtt` | Puente MQTT |
| Python visión | `opencv-python` (`cv2`), `ultralytics`, `torch` | Adquisición y procesamiento YOLO; **falta declarar y verificar instalación** |
| Node.js | `interfaz/Servidor/package.json` | Servidor de MAREA |

## 6. Inteligencia artificial

- **Modelo:** YOLO (pesos `servidor/modelos/aceite_v4_best.pt`).
- **Objetivo:** identificar posibles manchas de aceite sobre superficies acuáticas en imágenes.
- **Archivo de integración:** `servidor/vision_bridge.py`.
- **Lógica:** detectar y presentar resultados en la interfaz; **no se afirma activación automática de la bomba** por el modelo.
- **Confianza mínima:** pendiente de verificar en la configuración efectiva del detector y documentar con pruebas.
- **Validación requerida:** imágenes nuevas de webcam AO3 → procesamiento del modelo → resultados en MAREA; aún no demostrada de extremo a extremo.

## 7. Firebase

Firebase forma parte de la arquitectura documentada, pero esta entrega no incorpora evidencia suficiente para afirmar un esquema de base de datos activo ni sincronización real. **Pendiente:** documentar las colecciones/rutas efectivamente usadas y adjuntar pruebas sin datos privados, si se utiliza en la demostración final. No publicar cuentas de servicio ni credenciales.

## 8. Demostración y evidencias

**Video final de YouTube:**
Link: https://youtu.be/7O8GDazSPCk

**Fotografías históricas y del prototipo:** se incorporarán en [`media/`](media/) con identificación de etapa, fecha y descripción. No se presentarán fotografías de versiones previas como evidencia de funcionamiento de la versión final.

### Esquemáticos y montaje

La carpeta `hardware/` contiene el diagrama eléctrico general, el esquema de conexiones GPIO y fotografías del cableado interno de los tres prototipos desarrollados: NAUTILUS V1, V2 y V3.

- [Diagrama eléctrico](hardware/diagrama_electrico.png)
- [Esquema de conexiones GPIO](hardware/esquema_GPIO.png)

### Reporte final

El reporte final del proyecto NAUTILUS-V6 se encuentra disponible en la carpeta `docs/`.

**Archivo:** `docs/Reporte_Final_NAUTILUS_V6.pdf`

[Consultar reporte final de NAUTILUS-V6](docs/Reporte_Final_NAUTILUS_V6.pdf)

### Estado de las pruebas

[Verificación MQTT](docs/mqtt/verification.md): 203 pruebas automatizadas registradas en el entorno de desarrollo, con dobles de hardware. **No equivalen a pruebas en ESP32, sensores, motores o bomba físicos.** La validación sobre el prototipo y la visualización de datos reales en MAREA siguen pendientes de evidencia.

Se documentó además una prueba de concepto de webcam AO3 conectada a ESP32-S3: imágenes JPEG VGA recuperadas y un endpoint HTTP `/jpeg` en firmware experimental ESP-IDF. La integración continua con YOLO y MAREA no está confirmada.

## 9. Reporte final

[Consultar reporte final de NAUTILUS-V6](docs/Reporte_Final_NAUTILUS_V6.pdf)

El PDF ya existe en `docs/`; revisar que incluya las conclusiones individuales y anexos de evidencias de la versión final.

## 10. Retos técnicos, problemas conocidos y pendientes

1. La webcam AO3 requirió negociación USB/UVC experimental y reconstrucción JPEG; esa prueba aún no equivale a transmisión de video continuo en MAREA.
2. Las pruebas MQTT automatizadas no sustituyen la demostración de lecturas de sensores físicos ni de respuesta real de motores y bomba.
3. Es necesario validar alimentación, protecciones, límites y parada segura de actuadores antes de operación física.
4. Falta publicar el video final y completar las fotografías y esquemáticos del prototipo final.
5. Falta completar metadatos del equipo (matrículas, roles y usuarios GitHub), costo real y evidencias de Firebase si procede.
6. Falta confirmar el funcionamiento de la interfaz sin datos simulados y documentar las pruebas de detección sobre imágenes del prototipo.

## 11. Entrega y enlaces

- **Pull Request del equipo:** https://github.com/vetapia/SistemasProgramables/pull/34
- **Reporte:** [PDF final](docs/Reporte_Final_NAUTILUS_V6.pdf)
- **YouTube:** pendiente de integrar.
- **Moodle:** carga del PDF y enlaces a GitHub y YouTube pendiente de confirmar por el equipo.

> **Estado actual:** desarrollo de software documentado y materiales históricos disponibles. **La demostración final del prototipo físico todavía debe acreditarse**. Las evidencias se actualizarán a medida que se comprueben, sin atribuir a hardware real resultados de simulación.

## Evolución de los prototipos

Durante el desarrollo del proyecto NAUTILUS se construyeron tres versiones del vehículo acuático, con modificaciones en su estructura física, distribución de componentes y diseño general.

### NAUTILUS V1 — Primer prototipo

Primera versión desarrollada para realizar pruebas iniciales de construcción y funcionamiento. Se dispone de fotografías del vehículo, imágenes de su cableado interno y un video de prueba.

**Evidencias:** `hardware/NAUTILUS V1/` y `media/NAUTILUS V1/`.

### NAUTILUS V2 — Segundo prototipo

Segunda versión del vehículo desarrollada como parte del proceso de mejora del diseño. Durante las pruebas presentó problemas de flotabilidad y no consiguió mantenerse a flote adecuadamente, por lo que no se cuenta con un video de funcionamiento.

Esta limitación se documenta como uno de los retos técnicos encontrados durante el proyecto.

**Evidencias:** `hardware/NAUTILUS V2/` y `media/NAUTILUS V2/`.

### NAUTILUS V3 — Prototipo final

Tercera versión del vehículo, actualmente en proceso de integración y validación final. Esta versión reúne las mejoras realizadas durante las etapas anteriores y será utilizada para las pruebas físicas y la demostración final del sistema.

Las pruebas de sensores, comunicación MQTT, actuadores, visión artificial e interfaz MAREA se documentarán conforme se verifique su funcionamiento real.

**Evidencias:** `hardware/NAUTILUS V3/` y `media/NAUTILUS V3/`.