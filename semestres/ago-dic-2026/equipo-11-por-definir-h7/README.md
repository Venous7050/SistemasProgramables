# NAUTILUS-V6 — Equipo 11

## Proyecto final de Sistemas Programables

**Institución:** Tecnológico Nacional de México, Campus León
**Periodo:** Agosto–diciembre de 2026
**Equipo:** 11
**Proyecto:** NAUTILUS-V6

## 1. Descripción

NAUTILUS es un sistema robótico orientado al monitoreo de condiciones
acuáticas, incorporando sensores, actuadores, comunicación MQTT,
visión artificial y una interfaz de monitoreo denominada MAREA.

La versión NAUTILUS-V6 integra firmware MicroPython para ESP32,
un servidor Python, un módulo de inteligencia artificial basado
en YOLO y un servidor Node.js para la interfaz web.

## 2. Objetivo general

Integrar un sistema programable capaz de adquirir información
de sensores, gestionar actuadores, intercambiar mensajes MQTT
y procesar imágenes mediante inteligencia artificial para
apoyar la detección de aceite en superficies acuáticas.

## 3. Arquitectura general

El proyecto se organiza en los siguientes módulos:

- Firmware ESP32: adquisición de datos y control de actuadores.
- HAL: abstracción de sensores y dispositivos físicos.
- MQTT: comunicación entre la ESP32 y los servicios de software.
- Servidor Python: procesamiento e integración de servicios.
- Visión artificial: modelo YOLO entrenado para detectar aceite.
- MAREA: interfaz de supervisión para computadora y móvil.
- Firebase: integración para el intercambio y registro de datos.

![Arquitectura de NAUTILUS](docs/arquitectura.jpg)

## 4. Tabla HAL

| Componente | Interfaz | GPIO |
|---|---|---|
| Relé de bomba | Digital | 27 |
| Motor izquierdo, avance | Salida de control | 26 |
| Motor izquierdo, reversa | Salida de control | 25 |
| Motor derecho, avance | Salida de control | 32 |
| Motor derecho, reversa | Salida de control | 33 |
| Servomotor SG90 | PWM | 18 |
| Ultrasónico frontal, Trigger | Digital | 17 |
| Ultrasónico frontal, Echo | Digital | 16 |
| Ultrasónico tanque, Trigger | Digital | 23 |
| Ultrasónico tanque, Echo | Digital | 35 |
| IMU, SDA | I2C | 22 |
| IMU, SCL | I2C | 21 |
| GPS, RX | UART | 4 |
| GPS, TX | UART | 19 |
| Sensor óptico de nivel | ADC | 34 |

Los GPIO corresponden al archivo firmware/config.py de NAUTILUS-V6.
No deben reasignarse sin revisar el diseño de hardware.

![Pinout de NAUTILUS](docs/pinout.webp)

## 5. Estructura del proyecto

- firmware/: código MicroPython y HAL de ESP32.
- servidor/: servicios Python, comunicación MQTT e IA.
- servidor/modelos/: pesos del modelo YOLO.
- interfaz/PC/: interfaz MAREA para computadora.
- interfaz/Movil/: interfaz MAREA para dispositivos móviles.
- interfaz/Servidor/: servidor Node.js.
- docs/: documentación y diagramas.
- hardware/: evidencias y esquemas del hardware.
- media/: fotografías y recursos de demostración.
- sprints/: entregables y evidencias por sprint.

## 6. Inteligencia artificial

NAUTILUS-V6 incluye un módulo de visión artificial
para la detección de aceite mediante YOLO.

Archivo principal:
servidor/vision_bridge.py

Modelo entrenado:
servidor/modelos/aceite_v4_best.pt

El sistema contempla la integración de resultados del
procesamiento visual con los demás servicios de NAUTILUS.

## 7. Dependencias

### Servidor Python

Las dependencias están especificadas en:

servidor/requirements.txt

Instalación desde la carpeta del equipo:

    python -m pip install -r servidor/requirements.txt

### Servidor Node.js

El archivo de dependencias se encuentra en:

interfaz/Servidor/package.json

Instalación:

    cd interfaz/Servidor
    npm install

Los archivos de configuración privados deben prepararse
localmente antes de ejecutar los servicios.

## 8. Seguridad

No se incluyen contraseñas Wi-Fi, archivos .env con
credenciales reales ni llaves privadas de Firebase.

Los comandos para actuadores están sujetos a las
validaciones y mecanismos de seguridad del firmware.

## 9. Evidencias y estado de validación

Se dispone de código fuente y pruebas automatizadas
de distintos componentes de software.

Las pruebas en Python no sustituyen la validación de
sensores, motores, bomba y servomotor en hardware real.

La documentación de evidencias se incorporará en
las carpetas docs/, hardware/, media/ y sprints/.

## 10. Reporte final

El reporte final del proyecto NAUTILUS-V6 se encuentra disponible en la carpeta `docs/`.

**Archivo:** `docs/Reporte_Final_NAUTILUS_V6.pdf`

[Consultar reporte final de NAUTILUS-V6](https://github.com/Yohed-AI/SistemasProgramables/blob/ago-dic-2026/equipo-11/semestres/ago-dic-2026/equipo-11-por-definir-h7/docs/Reporte_Final_NAUTILUS_V6.pdf)

## 11. Video de demostración

Pendiente de incorporar el enlace al video horizontal,
con duración máxima de seis minutos.

## 12. Integrantes

- González Valderrama Carla Navil
- Torres Juárez Fabián
- Campos Govea Johan Yohed
## 13. Estado de la entrega

Versión de entrega: NAUTILUS-V6.

El repositorio reúne el firmware, los servicios de software,
la interfaz MAREA y el modelo de visión artificial.

Las funcionalidades que requieran hardware deben
validarse físicamente antes de declararse verificadas.

## Reporte final disponible

[Consultar reporte final de NAUTILUS-V6](docs/Reporte_Final_NAUTILUS_V6.pdf)
