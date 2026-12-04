# SmartLocker — Equipo 19

![Estado](https://img.shields.io/badge/estado-documentado-blue)
![Semestre](https://img.shields.io/badge/semestre-ago--dic--2026-blue)
![Materia](https://img.shields.io/badge/materia-Sistemas%20Programables-orange)

> **Semestre:** ago-dic-2026  
> **Materia:** Sistemas Programables — ISC TecNM León  
> **Integrantes:**

| Nombre | Matrícula | Rol | GitHub |
|--------|-----------|-----|--------|
| Carlos Enrique Martínez Bárcenas | 23240394 | Programación, topología y creación de Firebase | — |
| Christian Omar Mora Vázquez | 23241074 | Apoyo en programación y documentación | — |
| César Adrián Muñoz Vázquez | 23240346 | Construcción física del locker y armado del proyecto | [Proyecto SmartLocker](https://github.com/cesar21223/SistemasProgramables/tree/ago-dic-2026/equipo-19/semestres/ago-dic-2026/equipo-19-smartlocker) |

---

## Descripción General

SmartLocker controla el acceso a un locker mediante un PIN o reconocimiento facial, y reporta el estado de sensores y accesos. Un ESP32 integra teclado, sensores y cierre; MQTT comunica los componentes con la ESP32-CAM y el servidor Python, mientras Firebase y el panel web permiten consultar los registros. Se conserva la documentacion organizada por `Sprint 1` a `Sprint final`; cada fase cuenta con una carpeta `Reportes`. La carpeta `Entrega final` contiene una copia independiente y organizada para entregar el proyecto integral.

---

## Arquitectura del Sistema

![Arquitectura, conexiones y HAL](hardware/esquematico.png)

### Tópicos MQTT

| Tópico | Dirección | Descripción |
|--------|-----------|-------------|
| `smartlocker/equipo_7_esp32_6b29c81d/temp` | ESP32 → broker | Temperatura del DHT11 |
| `smartlocker/equipo_7_esp32_6b29c81d/hum` | ESP32 → broker | Humedad del DHT11 |
| `smartlocker/equipo_7_esp32_6b29c81d/dist` | ESP32 → broker | Distancia medida por HC-SR04 |
| `smartlocker/equipo_7_esp32_6b29c81d/ocupado` | ESP32 → broker | Estado de ocupación |
| `smartlocker/equipo_7_esp32_6b29c81d/estado` | ESP32 → broker | Estado del locker |
| `smartlocker/equipo_7_esp32_6b29c81d/alarma` | ESP32 → broker | Alarma por condición de luz |
| `smartlocker/equipo_7_esp32_6b29c81d/rostro` | ESP32 S1 → broker → WROVER y servidor IA | `1` inicia y `0` desactiva el modo de reconocimiento |
| `smartlocker/equipo_7_esp32_6b29c81d/foto` | ESP32 S1 → broker → ESP32-WROVER-E | Solicitud de captura y registro del acceso |
| `smartlocker/equipo_7_esp32_6b29c81d/cmd` | Servidor → ESP32 | Comando de apertura (`1`) |

El firmware usa un tópico compartido `/cmd`; buzzer, relevador y solenoide se accionan localmente según la lógica del ESP32.

---

## Hardware

| # | Componente | Tipo | Cantidad | Costo de referencia MXN |
|---|-----------|------|----------|------------------------|
| 1 | ESP32 S1 | Microcontrolador | 1 | $135 |
| 2 | ESP32-WROVER-E / ESP32-CAM | Cámara / microcontrolador | 1 | $579 |
| 3 | DHT11 | Sensor de temperatura y humedad | 1 | $46 |
| 4 | HC-SR04 | Sensor de distancia | 1 | $45 |
| 5 | LDR | Sensor de luz | 1 | $3 |
| 6 | Teclado matricial 4x4 | Entrada | 1 | $29 |
| 7 | Buzzer activo/PWM | Actuador acústico | 1 | $9 |
| 8 | Módulo relevador: control 5 V, contactos aptos para 120 V CA | Actuador de conmutación | 1 | $21 |
| 9 | Solenoide de 12 V | Actuador de cierre | 1 | $189 |
| 10 | Locker de madera y mecanismo de enganche | Estructura | 1 | Sin cotización comparable |
| 11 | Cargador/fuente de 12 V, 3 A | Alimentación | 1 | $185 |
| 12 | Cargador USB de 5 V, 2 A | Alimentación | 1 | $80 |
| 13 | Cable sencillo para electrónica, calibre 22 AWG | Cableado | 5 m | $20 |
| 14 | Base para ESP32 | Soporte | 1 | $50 (costo real indicado por el equipo) |

Los precios de referencia fueron consultados el **1 de diciembre de 2026** y no representan necesariamente lo que el equipo pagó, pues varios componentes ya estaban disponibles. El subtotal de los materiales con precio asignado es **$1,391 MXN**; no incluye la estructura de madera. Consulta [Materiales y estimación de costos](docs/materiales_y_costos.md) para ver fuentes, supuestos y alcance.

### Diagrama de conexiones

![Diagrama de conexiones](hardware/esquematico.png)

---

## Software y Firmware

Este proyecto corresponde al Equipo 19. El segmento `equipo_7` que aparece dentro del prefijo MQTT es el identificador técnico ya configurado en los dispositivos; no es el número del equipo académico. Esta carpeta contiene el paquete integral de entrega y sigue la estructura indicada en las guías: `firmware/`, `servidor/`, `firebase/`, `hardware/`, `interfaz/` y `docs/`. La carpeta hermana `Sprints/` conserva el histórico de cambios, reportes y entregables organizados por etapa. El índice de firmware por placa está en [firmware/README.md](firmware/README.md).

| Carpeta | Destino |
|---|---|
| `firmware/` (`main.py`, `configuracion.py`) y `hal/` | ESP32 S1 |
| `firmware/cam/` | ESP32-WROVER-E (ESP32-CAM) |
| `servidor/ia/` | Servidor local en Windows |

### Requisitos del servidor Python

Instala las dependencias indicadas en `servidor/requirements.txt` siguiendo el comando de ejecución que aparece abajo.

### Cómo ejecutar el sistema

1. Configura las credenciales Wi-Fi y los parámetros del montaje en `firmware/configuracion.py` y `firmware/cam/main.py`. El PIN `2005` de `PIN_CORRECTO` en `firmware/configuracion.py` es solo de ejemplo: cámbialo allí antes de usar el locker en una aplicación real.
2. Carga `main.py`, `configuracion.py` y la carpeta `hal/` de `firmware/` en la ESP32 S1, manteniendo `hal/` como subcarpeta y `firmware/cam/main.py` en la ESP32-CAM.
3. En una terminal, inicia el servidor MQTT disponible para el sistema.
4. Inicia el puente y el reconocedor desde la raíz del proyecto:

```cmd
py -m pip install -r "servidor\requirements.txt"
py "servidor\mqtt_bridge.py"
```

El panel web está publicado en [smartlocker-77c2e.web.app](https://smartlocker-77c2e.web.app/) y también puede abrirse localmente. Firebase y MQTT requieren conexión a Internet.

### Librerías ESP32 (MicroPython)

| Librería | Uso |
|---------|-----|
| `machine` | GPIO, PWM y pines |
| `network` | Conexión Wi-Fi |
| `umqtt.simple` | Cliente MQTT de la placa |
| `dht` | Lecturas DHT11 |

### Librerías servidor Python

| Librería | Uso |
|---------|-----|
| `paho-mqtt` | Comunicación MQTT |
| `opencv-python` | Detección y comparación de rostros |
| `numpy` | Conversión y procesamiento de imagen |
| `requests` | Captura HTTP desde la ESP32-CAM |

---

## Inteligencia Artificial

- **Modelo:** OpenCV Haar Cascade para detectar el rostro e histogramas para comparar la captura con la referencia.
- **Qué detecta:** Presencia de rostro y similitud entre la captura de la cámara y la imagen autorizada.
- **Decisión:** Si la similitud es igual o mayor que `0.29`, el servidor publica `1` en el tópico `/cmd`.
- **Referencia requerida:** coloca una foto que cumpla `servidor/ia/permitidos/INSTRUCCIONES.txt` en `servidor/ia/permitidos/autorizado.jpg`. La imagen personal no está incluida en el paquete.

---

## Demostración

**Video demostrativo:** [Ver video](https://youtu.be/l1iNZ4U15hg)  
**Simulación Wokwi:** [Abrir simulación](https://wokwi.com/projects/475606090794091521)

Las fotografías del prototipo y la captura de Firebase poblada se encuentran en `evidencias/`; la misma captura se conserva como evidencia de Sprint 3. [Ver captura Firebase poblada](evidencias/Firebase%20poblada.png).

---

## HAL — Hardware Abstraction Layer

| # | Componente | Pin ESP32 | Tópico MQTT | Unidad / comportamiento | Rango válido |
|---|-----------|-----------|-------------|-------------------------|-------------|
| 1 | DHT11 | GPIO 4 | `/temp`, `/hum` | °C, %RH; cada 10 s | Según fabricante |
| 2 | HC-SR04 | GPIO 5 TRIG, GPIO 18 ECHO | `/dist`, `/ocupado` | cm; cada 15 s; ocupado si < 9 cm | Según montaje |
| 3 | LDR | GPIO 34 (entrada digital) | `/alarma` | Nivel lógico de luz; evento local | 0/1 |
| 4 | Buzzer activo/PWM | GPIO 25 | Sin tópico propio; control local | Beep y alarma por PWM | Frecuencias configuradas en firmware |
| 5 | Módulo relevador con control de 5 V, contactos aptos para 120 V CA, activo en LOW | GPIO 23 | Sin tópico propio; control local | Conmutación de alimentación | Salida digital |
| 6 | Solenoide de 12 V | Sin GPIO propio; carga conmutada por GPIO 23 a través del relevador | `/cmd` activa la secuencia local | Pulso de 1500 ms por defecto | 12 V; verificar fuente y montaje |

El buzzer, el relevador y el solenoide son tres actuadores distintos. El módulo relevador tiene entrada de control de 5 V y contactos aptos para 120 V CA; en este montaje conmuta la etapa de potencia del solenoide; el solenoide desplaza el mecanismo de cierre. La pantalla OLED se usó solo durante pruebas iniciales de sensores y no forma parte del montaje final.

---

## Esquema Firebase

```text
/accesos/{id}
  hora: fecha y hora
  formato: RGB565
  ancho: 160
  alto: 120
  foto: imagen codificada en Base64
  metodo: "acceso"
```

El panel web muestra los accesos almacenados en Realtime Database. Las reglas vigentes están en `firebase/reglas.json` y el detalle del esquema en `firebase/esquema.md`.

---

## Retos técnicos encontrados

1. Ajustar la posición del solenoide y el enganche para que el movimiento mecánico no quede limitado por fricción o falta de espacio.
2. Mantener sincronizados el formato RGB565, la resolución de captura, la IP de la cámara y el proceso de reconocimiento.
3. Integrar sensores, firmware, MQTT, cámara, Firebase y la interfaz sin perder la coherencia de los estados registrados.

---

## Organización de carpetas

El proyecto se organiza en dos carpetas: `Entrega final/` contiene el paquete integral y `Sprints/` conserva únicamente el historial de cambios, reportes y entregables organizados por etapa.

---

*Sistemas Programables · ISC TecNM León · ago-dic-2026*


## Repositorio GitHub

- [Proyecto SmartLocker — Equipo 19](https://github.com/cesar21223/SistemasProgramables/tree/ago-dic-2026/equipo-19/semestres/ago-dic-2026/equipo-19-smartlocker)







