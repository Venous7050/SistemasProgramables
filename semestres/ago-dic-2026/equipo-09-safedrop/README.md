# SafeDrop IA — Buzón inteligente

![Estado](https://img.shields.io/badge/estado-prototipo%20funcional-brightgreen)
![Semestre](https://img.shields.io/badge/semestre-ago--dic--2026-blue)
![Materia](https://img.shields.io/badge/materia-Sistemas%20Programables-orange)

> **Semestre:** ago-dic-2026  
> **Materia:** Sistemas Programables — ISC TecNM León  
> **Equipo:** 09  
> **Integrantes:**

| Nombre | Matrícula | Rol | GitHub |
|--------|-----------|-----|--------|
| Alan Medina Rivas | 23240426 | 🔧 Firmware ESP32, 🧠 servidor Python/IA, ☁️ Firebase, interfaz e integración IoT | [@Medrivs](https://github.com/Medrivs) |
| Víctor Hugo Ojeda Cabrera | 23240390 | 🔩 Propuesta, hardware, carcasa, montaje electrónico y pruebas físicas | [@Voguh23](https://github.com/Voguh23) |

Ambos integrantes colaboraron en la integración, las pruebas y la resolución de problemas. Véase la distribución detallada de responsabilidades en el [reporte final](docs/reporte_final.md).

---

## 📌 Descripción General

SafeDrop IA ayuda a las personas que reciben paquetes en su domicilio cuando no pueden atender personalmente al repartidor, reduciendo la exposición de las entregas y facilitando su registro. El buzón combina pases QR temporales de un solo uso, detección de personas mediante visión artificial, iluminación automática y confirmación del depósito por peso para ordenar el bloqueo del seguro después de cerrar manualmente la puerta. Un dashboard local permite consultar sensores, generar pases y revisar visitas y entregas registradas en Cloud Firestore.

---

## 🏗️ Arquitectura del Sistema

![Arquitectura del sistema](hardware/arquitectura.svg)

### Tópicos MQTT

| Tópico | Dirección | Descripción |
|--------|-----------|-------------|
| `safedrop/sensores/pir` | ESP32 → Broker | Detección de movimiento |
| `safedrop/sensores/ldr` | ESP32 → Broker | Nivel de iluminación ADC |
| `safedrop/sensores/distancia` | ESP32 → Broker | Distancia ultrasónica en cm |
| `safedrop/sensores/peso_raw` | ESP32 → Broker | Cuentas RAW de HX711 |
| `safedrop/sensores/peso_g` | ESP32 → Broker | Peso estimado en gramos |
| `safedrop/camara/cmd` | Broker → ESP32-S3 | Solicitud de captura |
| `safedrop/camara/foto` y `safedrop/camara/ia` | ESP32-S3 → Broker | Aviso de captura; las imágenes BMP se descargan por HTTP |
| `safedrop/camara/estado` | ESP32-S3 → Broker | Estado de cámara |
| `safedrop/rele/cmd` | Broker → ESP32 | Control de iluminación |
| `safedrop/buzzer/cmd` | Broker → ESP32 | Avisos sonoros |
| `safedrop/v5/seguro/reto/solicitud` | Broker → ESP32 | Solicitud de reto para autenticar apertura |
| `safedrop/v5/seguro/reto/respuesta` | ESP32 → Broker | Respuesta del reto |
| `safedrop/v5/seguro/cmd` | Broker → ESP32 | Orden autenticada del seguro |
| `safedrop/v5/seguro/ack` | ESP32 → Broker | Confirmación de procesamiento de la orden |
| `safedrop/estado/puerta` | ESP32 → Broker | Estado ordenado del seguro |
| `safedrop/estado/rele` | ESP32 → Broker | Estado de iluminación |
| `safedrop/eventos/qr` | Servidor → Broker → ESP32 | Resultado de autorización QR |
| `safedrop/eventos/objeto` | ESP32 → Broker | Evento de proximidad |
| `safedrop/eventos/paquete` y `safedrop/eventos/paquete_datos` | ESP32 → Broker | Depósito y datos de peso |
| `safedrop/peso/cmd` | Broker → ESP32 | Operaciones de peso |
| `safedrop/estado/peso` | ESP32 → Broker | Estado del sistema de pesaje |

Los identificadores internos del protocolo se conservan por compatibilidad con el firmware y los datos existentes. La comunicación MQTT opera en la red privada del prototipo; las fotografías se transfieren por HTTP.

---

## 🛠️ Hardware

| # | Componente | Tipo | Cantidad | Costo aprox. MXN |
|---|-----------|------|----------|-----------------:|
| 1 | ESP32 DevKit | Microcontrolador de control | 1 | $135 |
| 2 | ESP32-S3 CAM con OV3660 | Microcontrolador de visión | 1 | $360 |
| 3 | PIR HC-SR501 | Sensor de movimiento | 1 | $29 |
| 4 | LDR LM393 | Sensor de iluminación | 1 | $24 |
| 5 | HC-SR04 | Sensor ultrasónico | 1 | $29 |
| 6 | Relé de dos canales (un canal utilizado) | Actuador de iluminación | 1 | $45 |
| 7 | Buzzer activo | Actuador sonoro | 1 | $15 |
| 8 | SG90 | Servomotor del seguro | 1 | $39 |
| 9 | Celda de carga de 5 kg + HX711 | ⭐ Sensor no convencional | 1 conjunto | $101 |
| 10 | Resistencias de 2 kΩ y 3 kΩ | Divisor de tensión | 2 | $6 |
| 11 | Fuentes USB de 5 V | Alimentación | 3 | $240 |
| 12 | Cables y consumibles | Montaje | 1 lote | $100 |
| 13 | Iluminación y accesorios | Complementos | 1 lote | $60 |
| **Total estimado** | | | | **$1,183 MXN** |

> El presupuesto es una estimación documentada, no un comprobante de gasto. Supera la referencia de $800 MXN de la plantilla; no incluye costo de la computadora disponible ni envío. Véase el [reporte final](docs/reporte_final.md).

### Diagrama de conexiones

![Diagrama de conexiones](hardware/esquematico_control.svg)

El esquema representa el circuito de control de baja tensión. Para detalles de alimentación, divisor de tensión, GND compartida y montaje, consultar el [diagrama eléctrico](hardware/diagrama_electrico.md) y la [guía de montaje](hardware/montaje_protoboard.md).

---

## 💻 Software y Firmware

### Requisitos del servidor Python

Windows, Python compatible con las dependencias (por ejemplo, Python 3.12), Mosquitto, Thonny para instalación de firmware y red Wi-Fi privada. La siguiente preparación se realiza una sola vez desde la carpeta del proyecto; conservar el entorno existente si funciona.

```powershell
cd servidor
py -3.12 -m venv .venv_ia
.\.venv_ia\Scripts\python.exe -m pip install torch torchvision --index-url https://download.pytorch.org/whl/cpu
.\.venv_ia\Scripts\python.exe -m pip install -r requirements.txt
.\.venv_ia\Scripts\python.exe -c "from ultralytics import YOLO; YOLO('yolo11n.pt')"
```

Configurar las credenciales privadas de Firebase, Wi-Fi y la clave del servo según el [manual de instalación](docs/manual_instalacion.md). No subir archivos de configuración privados a GitHub.

### Cómo ejecutar el sistema completo

**1. Levantar el broker MQTT** (en una terminal aparte, si no está activo como servicio):

Desde `servidor/`, con el firewall limitado a las ESP32 y una red privada aislada:

```powershell
mosquitto -c ".\mosquitto.conf" -v
```

La [configuración de referencia y política de acceso](servidor/README.md#broker-mqtt-de-laboratorio-windows) explica el listener TCP 1883 y el acceso sin autenticación MQTT en laboratorio. No utilizar en una red pública; las plantillas declaran `MQTT_USER = None` y `MQTT_PASS = None`.

El lanzador verifica el puerto 1883 e intenta iniciar el servicio de Windows si es necesario. No iniciar una segunda instancia.

**2. Cargar firmware en las ESP32:**

Abrir Thonny → conectar la placa correspondiente → copiar los archivos de MicroPython indicados a su raíz.

| ESP32 de control | ESP32-S3 de cámara |
|------------------|-------------------|
| `firmware/main.py` | `firmware/cam/main.py` |
| `firmware/seguro.py` | `config.py` privado (basado en el ejemplo de cámara) |
| `firmware/hal/hx711.py` | Firmware MicroPython compatible con `camera` |
| `config.py` privado (basado en el ejemplo HAL) | `umqtt.simple` |
| `umqtt.simple` | |

Desalimentar el SG90 al actualizar el firmware. Si las placas ya funcionan, no es necesario reinstalarlas para actualizar el servidor. Encenderlas con la plataforma vacía para la tara.

**3. Ejecutar el servidor de IA y el sistema integrado:**

Desde la carpeta `servidor/`, ejecutar:

```cmd
INICIAR_SAFEDROP.cmd
```

Seleccionar **1 — Iniciar SafeDrop IA**, introducir la IP actual de la cámara y confirmar las condiciones de integración. El lanzador coordina `mqtt_bridge.py` (entrada de captura, MQTT, QR e IA), el monitor Firebase, la sincronización de evidencias y el dashboard. No ejecutar esos procesos por separado junto al lanzador.

**4. Abrir el dashboard:**

[http://127.0.0.1:8083/](http://127.0.0.1:8083/) — generar un pase QR, consultar sensores, visitas, actividad y diagnóstico.

Usar únicamente red privada de prueba, supervisión presencial y capturas consentidas. El prototipo no mide la posición física de la puerta ni del seguro.

### Librerías ESP32 (MicroPython — corren en la placa)

| Librería | Uso |
|---------|-----|
| `umqtt.simple` | Cliente MQTT |
| `machine` | GPIO, ADC, PWM y temporización del ultrasónico |
| `network` | Conexión Wi-Fi |
| `time` | Temporizadores, intervalos y estabilidad |
| `camera` | Captura con OV3660 en ESP32-S3 |
| `socket`, `struct`, `gc` | Servicio HTTP, formato de imagen y memoria |
| `hx711` | Driver de celda de carga |
| `seguro` | Módulo propio de autenticación y control del depósito |

### Librerías servidor Python (corren en la PC)

| Librería | Versión declarada | Uso |
|---------|-------------------|-----|
| paho-mqtt | ≥ 2.0, < 3.0 | Cliente MQTT |
| opencv-python | Sin fijar | Procesamiento y anotación de imágenes |
| numpy | Sin fijar | Operaciones con matrices e imágenes |
| pyzbar | Sin fijar | Decodificación de QR |
| firebase-admin | 7.8.0 | Escritura y consulta en Cloud Firestore |
| ultralytics | 8.4.220 | Inferencia con YOLO11n |
| torch / torchvision | Compatible con CPU | Motor de inferencia |
| requests | Sin fijar | Descarga HTTP de fotografías |
| qrcode[pil] | Sin fijar | Generación de pases QR |
| sqlite3 | Biblioteca estándar | Persistencia local y consumo de pases |
| hmac / hashlib | Biblioteca estándar | Autenticación de órdenes e identificación de pases |

Las versiones corresponden a [requirements.txt](servidor/requirements.txt); las dependencias no fijadas se indican como tales.

---

## 🧠 Inteligencia Artificial

- **Modelo:** YOLO11n preentrenado mediante Ultralytics, ejecutado en CPU; OpenCV y pyzbar complementan el procesamiento de QR.
- **Qué detecta:** personas (clase 0 del modelo), sin identificar su identidad; lectura de códigos QR por un proceso independiente.
- **Cómo toma decisiones:** el PIR inicia una visita y el servidor solicita hasta cinco imágenes BMP de 320 × 240. YOLO registra presencia, confianza y fotografías; la autorización depende exclusivamente de un QR temporal válido y de un solo uso. El servidor solicita la apertura autenticada del SG90 y el controlador exige una referencia de peso estable. Después del depósito y del cierre manual de la puerta, el controlador espera diez segundos con peso válido antes de ordenar el bloqueo.
- **Confianza mínima aceptada:** 25 % (0.25); tamaño de inferencia normal de 640 px. La confianza de cada detección no equivale a una medición de precisión global del modelo.

---

## 🎥 Demostración

**Video demostrativo (YouTube):** [Ver video demostrativo](https://youtu.be/F2PtX9Z8NW0).

### Fotos del prototipo final

| Vista frontal | Vista interna | Sistema en operación |
|--------------|---------------|----------------------|
| ![Vista frontal](media/evidencias_finales/montaje/01-fachada.jpg) | ![Vista interna](media/evidencias_finales/montaje/04-interior.jpg) | ![Dashboard en operación](media/evidencias_finales/dashboard/09-inicio.jpg) |

[Galería completa de evidencias](media/evidencias_finales/README.md) · [Fotografías del montaje](media/evidencias_montaje/README.md)

**Resultados reportados el 3 de diciembre de 2026:** 66 pruebas automatizadas aprobadas (2.863 s, salida 0), diez ciclos consecutivos de recepción, rechazo de pases reutilizados y caducados, registro en Firebase y arranque de las placas sin Thonny. La batería debe repetirse tras la reorganización de archivos; la cancelación física del bloqueo al retirar el paquete fue confirmada por el equipo el 8 de diciembre de 2026.

[Consultar resultados y alcance](docs/resultados.md) · [Captura de las pruebas](media/evidencias_finales/pruebas/13-pruebas-66.jpg)

---

## 📋 HAL — Hardware Abstraction Layer

| # | Componente | Pin ESP32 | Tópico MQTT | Unidad | Rango válido / criterio |
|---|-----------|-----------|-------------|--------|-------------------------|
| 1 | PIR HC-SR501 | GPIO27 | `safedrop/sensores/pir` | Estado digital | 0 / 1 |
| 2 | LDR LM393 | GPIO34 (ADC1) | `safedrop/sensores/ldr` | ADC de 12 bits | 0–4095; oscuridad ≥3000, claridad ≤2500 |
| 3 | HC-SR04 | GPIO18 TRIG / GPIO19 ECHO | `safedrop/sensores/distancia` | cm | Cerca ≤17; libre ≥18 |
| 4 | Relé | GPIO26 | `safedrop/rele/cmd` | Estado digital | 0 / 1, activo LOW; AUTO/ON/OFF |
| 5 | Buzzer | GPIO25 | `safedrop/buzzer/cmd` | ms | 80, 150, 500 o 1000 por pulso |
| 6 | SG90 | GPIO23 PWM | `safedrop/v5/seguro/cmd` | µs | 1400 cierre / 1600 apertura; 50 Hz, 700 ms |
| 7 | HX711 + celda de carga | GPIO32 DT / GPIO33 SCK | `safedrop/sensores/peso_g`, `safedrop/sensores/peso_raw` | g estimados / RAW | −15 a 5000 g admitidos; incremento mínimo 20 g |
| 8 | ESP32-S3 + OV3660 | MCU separado | `safedrop/camara/cmd`, `safedrop/camara/ia`, `safedrop/camara/foto` | píxeles BMP | 320 × 240; vista previa 96 × 72 |

Los valores son parámetros operativos del firmware, no mediciones independientes de exactitud. El sensor ultrasónico usa divisor de tensión y el servomotor requiere alimentación de 5 V independiente con GND común.

[Tabla HAL completa](hardware/tabla_hal.md)

---

## 🔥 Esquema Firebase

Cloud Firestore utiliza colecciones en la raíz de la base de datos. Los nombres históricos de las colecciones de evidencias se mantienen para preservar la compatibilidad.

```text
Cloud Firestore (default)
├── sensores/{id}
│   ├── pir
│   ├── ldr
│   ├── distancia_cm
│   ├── peso_g
│   └── fecha
├── eventos_ia/{id}
│   ├── estado
│   ├── personas
│   ├── confianzas_pct
│   └── tiempo_ia_s
├── autorizaciones/{id}
│   ├── estado
│   └── fecha
├── entregas/{id}
│   ├── visita_id
│   ├── estado
│   ├── peso_total_g
│   ├── peso_base_g
│   ├── peso_paquete_estimado_g
│   ├── seguro_ordenado
│   └── cierre_fisico_verificado
├── estado_actual/
│   ├── sensores
│   └── dispositivos
│       ├── rele
│       ├── seguro_ordenado
│       ├── camara
│       └── mqtt_conectado
├── visitas_v4_ensayo/{id}
│   ├── inicio
│   ├── estado
│   ├── fotos
│   ├── qr_autorizado_v50
│   └── actuacion
└── evidencias_v4_ensayo/{id}
    ├── visita_id
    ├── hora
    ├── jpeg
    └── bytes
```

Las fotografías de visitas se almacenan como JPEG acotado; la evidencia de un QR reconocido y autorizado se conserva en la carpeta privada de la PC. No publicar claves, pases ni imágenes privadas. El campo de cierre físico no constituye una medición de posición.

[Esquema y reglas de Firebase](firebase/esquema.md)

---

## ⚠️ Retos técnicos encontrados

1. **Captura de cámara y memoria:** las primeras pruebas presentaron errores de resolución, desbordamiento del búfer e inversión de imagen. Se estabilizó el flujo de captura y descarga HTTP BMP con el módulo OV3660.
2. **Conectividad y coordinación IoT:** se resolvieron dificultades de Wi-Fi, MQTT, direcciones IP y tiempos de espera con un lanzador que verifica servicios y coordina los cuatro procesos.
3. **Autorización automática:** se pasó de pruebas de QR a pases temporales de un solo uso y órdenes autenticadas mediante reto HMAC, separando la detección de personas de la autorización.
4. **Mecanismo del seguro:** se ajustaron el pasador, la alimentación independiente y los pulsos del SG90 hasta conseguir apertura y bloqueo; la puerta se cierra manualmente.
5. **Confirmación de depósito:** se integró tara, referencia estable, filtrado de HX711 y cancelación del bloqueo si falta peso válido. El peso es estimado y no sustituye un sensor de posición.
6. **Registro y evidencia:** se integraron Firebase, galería, actividad y respaldo privado, preservando los datos previos y evitando publicar credenciales o pases.

### Documentación complementaria

| Recurso | Contenido |
|---------|-----------|
| [Manual de instalación](docs/manual_instalacion.md) | Configuración y puesta en marcha |
| [Manual de usuario](docs/manual_usuario.md) | Operación del dashboard y recepción |
| [Reporte final](docs/reporte_final.md) | Desarrollo, responsabilidades, resultados y conclusiones grupal e individuales de ambos integrantes |
| [Resultados](docs/resultados.md) | Validaciones, evidencias y limitaciones |
| [Pruebas automatizadas](servidor/pruebas/README.md) | Ejecución de la batería |
| [Guion del video](docs/guion_video.md) | Demostración del prototipo |

---

*Sistemas Programables · ISC TecNM León · ago-dic-2026*
