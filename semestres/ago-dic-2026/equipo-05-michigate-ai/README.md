#  ⡞⠳⣄⣀⣠⠞⢷ ֹ۪ MichiGate AI — Sistema Inteligente de Control de Acceso para Mascotas

![ESP32](https://img.shields.io/badge/Hardware-ESP32%20WROVER%20%26%20DevKit-blue?style=flat-square)
![MicroPython](https://img.shields.io/badge/Firmware-MicroPython-yellow?style=flat-square)
![Python](https://img.shields.io/badge/IA%20Server-Python%203.11%20%7C%20YOLOv8-green?style=flat-square)
![MQTT](https://img.shields.io/badge/Protocolo-MQTT%20(Mosquitto)-purple?style=flat-square)
![Firebase](https://img.shields.io/badge/Cloud-Firebase%20Firestore-orange?style=flat-square)
![Expo](https://img.shields.io/badge/App-React%20Native%20%2F%20Expo-000020?style=flat-square)

**MichiGate AI** es un prototipo IoT de control de acceso automatizado para mascotas que combina **identificación por radiofrecuencia (RFID)** con **visión por computadora (YOLOv8)**. A diferencia de las puertas convencionales para mascotas que dependen únicamente de un collar o sensor de proximidad, MichiGate aplica una **doble validación en tiempo real**: la compuerta se abre exclusivamente cuando detecta un llavero/collar RFID autorizado **y** confirma visualmente la presencia del gato frente a la cámara.

---

##  Tabla de Contenidos

- [Características Principales](#-características-principales)
- [Arquitectura del Sistema](#-arquitectura-del-sistema)
- [Hardware y Materiales](#-hardware-y-materiales)
- [Estructura del Repositorio](#-estructura-del-repositorio)
- [Requisitos Previos](#-requisitos-previos)
- [Instalación y Configuración](#-instalación-y-configuración)
- [Ejecución del Sistema](#-ejecución-del-sistema)
- [Flujo de Funcionamiento y Pruebas](#-flujo-de-funcionamiento-y-pruebas)
- [Problemas Presentados y Soluciones](#-problemas-presentados-y-soluciones)
- [Trabajo Futuro](#-trabajo-futuro)
- [Autores y Créditos](#-autores-y-créditos)
- [Licencia](#-licencia)

---

##  Características Principales

* **Doble Validación de Seguridad:** Requiere coincidencia simultánea entre una credencial RFID registrada (ventana activa de 10 segundos) y la detección de clase `cat` mediante YOLOv8.
* **Arquitectura Distribuida en Tiempo Real:** Separación de cargas entre captura de video (ESP32-WROVER), inferencia neuronal (servidor Python) y control de sensores/actuadores (ESP32-DevKit) comunicados por MQTT.
* **Transmisión de Video a Color (`RGB565`):** Envío optimizado de cuadros QVGA (`320×240`) con control de búfer (`GrabMode.LATEST`) e intervalo de 300 ms para evitar saturación en la red Wi-Fi.
* **Cierre Automático e Indicadores Locales:** La compuerta se cierra automáticamente tras 3 segundos sin presencia del gato; cuenta con retroalimentación visual (LED RGB) y sonora (buzzer) para accesos autorizados y denegados.
* **Trazabilidad en la Nube y App Móvil:** Registro automático de eventos (`autorizado` / `denegado`), fecha, hora y capturas de evidencia sincronizados con **Firebase Firestore** y visualizados desde **michigate-app** (Expo).
* **Automatización de Arranque:** Scripts `.bat` para levantar Mosquitto, el servidor de IA y la aplicación móvil con un solo clic.

---

##  Arquitectura del Sistema

```text
┌─────────────────────────┐          MQTT (Wi-Fi)          ┌──────────────────────────┐
│     ESP32-WROVER        │ ─── michigate/cam/frame ─────► │   Broker Mosquitto       │
│  (Cámara OV2640 RGB565) │       (QVGA 320x240)           │   (Puerto 1883)          │
└─────────────────────────┘                                └───────┬──────────▲───────┘
                                                                   │          │
┌─────────────────────────┐          MQTT (Wi-Fi)                  │          │
│     ESP32-DevKit        │ ◄── Comandos (Servo/LED/Buzzer) ───────┘          │
│  • Lector RFID RC522    │ ─── Lectura UID RFID ─────────────────────────────┘
│  • Servomotor (GPIO 4)  │                                        │
│  • LED RGB & Buzzer     │                                        ▼
└─────────────────────────┘                                ┌──────────────────────────┐
                                                           │   Servidor IA (Python)   │
┌─────────────────────────┐                                │  • OpenCV + YOLOv8n      │
│   App Móvil (Expo Go)   │ ◄── Sincronización Tiempo Real │  • Lógica Doble Filtro   │
│   Historial de Accesos  │      ┌──────────────────┐      │  • Capturas y Logs       │
└─────────────────────────┘      │ Firebase Cloud   │ ◄────┴──────────────────────────┘
                                 │   (Firestore)    │
                                 └──────────────────┘
```

### Tópicos MQTT Utilizados

| Tópico MQTT | Publicador | Suscriptor | Descripción |
| :--- | :--- | :--- | :--- |
| `michigate/cam/frame` | ESP32-WROVER | Servidor IA | Envía el búfer binario en formato `RGB565` (153,600 bytes por frame). |
| `michigate/rfid/uid` | ESP32-DevKit | Servidor IA | Publica el identificador hexadecimal de la tarjeta o llavero leído. |
| `michigate/actuadores` | Servidor IA | ESP32-DevKit | Envía las órdenes de control (`autorizado`, `denegado`, `cerrar`). |

---

##  Hardware y Materiales

| Componente | Especificación | Voltaje de Operación | Función en el Sistema |
| :--- | :--- | :--- | :--- |
| **ESP32-WROVER** | Módulo con PSRAM y cámara OV2640 | 5 V (vía USB / `VIN`) | Captura y transmisión continua de video por Wi-Fi. |
| **ESP32-DevKit** | Microcontrolador ESP32 de 30/38 pines | 5 V (vía USB / `VIN`) | Lectura SPI del RFID y control PWM/GPIO de actuadores. |
| **Módulo RFID RC522** | Lector MFRC522 (13.56 MHz) + Llaveros | **3.3 V estricto** | Identificación de credenciales autorizadas (ej. `0978153A`). |
| **Servomotor** | Micro-servo SG90 / MG90S (Señal en `GPIO 4`) | 5 V (con tierra común) | Mecanismo físico de apertura y cierre de la compuerta. |
| **LED RGB + Resistencias** | Cátodo/Ánodo común + 220 Ω | 3.3 V (GPIO) | Señalización de estado (Verde: autorizado / Rojo: denegado). |
| **Buzzer Activo** | Zumbador piezoeléctrico | 3.3 V (GPIO) | Alerta sonora de 1 segundo ante intentos denegados. |
| **Alimentación** | 2 adaptadores de pared USB (5 V / 2 A) | 110 V AC $\rightarrow$ 5 V DC | Alimentación independiente y estable para cada placa. |

>  **Advertencia de voltaje:** El módulo lector **RFID RC522** funciona exclusivamente a **3.3 V**. Conectarlo a una línea de 5 V dañará el chip de forma permanente.

---

##  Estructura del Repositorio

```text
equipo-05-michigate-ai/
├── firmware/
│   ├── esp32_cam/
│   │   └── main.py                 # Firmware MicroPython para captura RGB565 y envío MQTT
│   └── esp32_devkit/
│       └── main.py                 # Firmware MicroPython para RC522, servo, LED RGB y buzzer
├── servidor/
│   └── ia/
│       ├── detectar_gato.py        # Servidor principal: MQTT + OpenCV + YOLOv8 + Firebase
│       ├── yolov8n.pt              # Pesos del modelo preentrenado YOLOv8 Nano
│       ├── firebase-key.json       # Credenciales privadas de Firebase (ignorado en Git)
│       ├── log_decisiones.txt      # Registro local de auditoría de eventos
│       └── capturas/               # Evidencia fotográfica de detecciones
├── michigate-app/
│   ├── App.js                      # Interfaz móvil desarrollada en React Native / Expo
│   ├── package.json                # Dependencias de la aplicación móvil
│   └── ...
├── scripts/
│   ├── iniciar_michigate.bat       # Lanzador general (Mosquitto + Servidor IA + App Expo)
│   ├── iniciar_ia.bat              # Lanzador directo del servidor de visión artificial
│   └── iniciar_app.bat             # Lanzador directo de la aplicación móvil
├── .gitignore                      # Exclusión de credenciales, entornos virtuales y caché
└── README.md                       # Documentación del proyecto
```

---

##  Requisitos Previos

* **Sistema Operativo:** Windows 10 / 11 (para uso de los lanzadores `.bat`) o Linux/macOS.
* **Python 3.11** con las siguientes librerías:
  ```bash
  pip install opencv-python ultralytics paho-mqtt firebase-admin numpy
  ```
* **Eclipse Mosquitto:** Broker MQTT instalado y configurado en el puerto `1883`.
* **Node.js (LTS) y Expo CLI:** Para ejecutar la aplicación móvil en **Expo Go**.
* **Thonny IDE (o `mpremote`):** Para cargar los archivos `main.py` en las placas ESP32 con MicroPython.

---

##  Instalación y Configuración

### 1. Clonar el repositorio
```bash
git clone https://github.com/angelricardo127/equipo-05-michigate-ai.git
cd equipo-05-michigate-ai
```

### 2. Configurar el Broker Mosquitto
Asegúrate de que `mosquitto.conf` permita conexiones desde la red local en el puerto `1883`:
```conf
listener 1883 0.0.0.0
allow_anonymous true
```
Verifica la IP local de tu computadora con `ipconfig` (por ejemplo, `192.168.1.11`) y asegúrate de que el firewall de Windows permita el tráfico en el puerto `1883`.

### 3. Configurar el Servidor de IA y Firebase
1. Descarga tu archivo de credenciales de cuenta de servicio desde la consola de Firebase, renómbralo a **`firebase-key.json`** y colócalo dentro de `servidor/ia/`. *(Este archivo está protegido en `.gitignore` y nunca debe subirse al repositorio).*
2. Verifica que `BROKER` en `servidor/ia/detectar_gato.py` coincida con la IP de tu servidor.

### 4. Cargar el Firmware en las placas ESP32
1. Abre **Thonny**, selecciona el intérprete **MicroPython (ESP32)** y conecta la **ESP32-WROVER**.
2. Edita las credenciales de red en `main.py` (deben corresponder a una red Wi-Fi de **2.4 GHz**):
   ```python
   WIFI_SSID = "TU_RED_WIFI_2.4G"
   WIFI_PASS = "TU_CONTRASEÑA_WIFI"
   BROKER = "192.168.1.11"
   ```
3. Guarda el archivo como `main.py` dentro de la memoria del dispositivo y presiona el botón físico **EN/RST**.
4. Repite el mismo procedimiento con la **ESP32-DevKit** cargando su respectivo `main.py` (asegurando los UID autorizados de tus llaveros RFID).

### 5. Instalar dependencias de la App Móvil
```bash
cd michigate-app
npm install
```

---

##  Ejecución del Sistema

### Opción A: Arranque Automático en Windows (Recomendado)
1. Conecta ambas placas ESP32 a sus adaptadores de pared de **5 V** y espera 5–10 segundos a que se enlacen al Wi-Fi.
2. Haz doble clic sobre **`iniciar_michigate.bat`**. El script verificará si Mosquitto está activo en el puerto `1883` y abrirá automáticamente las ventanas del **Servidor IA** y de **Expo**.
3. Escanea el código QR con la app **Expo Go** en tu teléfono (conectado a la misma red Wi-Fi).

### Opción B: Arranque Manual
1. **Terminal 1 (Broker MQTT):**
   ```bash
   mosquitto -c "C:\Program Files\mosquitto\mosquitto.conf" -v
   ```
2. **Terminal 2 (Servidor IA):**
   ```bash
   cd servidor/ia
   python detectar_gato.py
   ```
3. **Terminal 3 (App Móvil):**
   ```bash
   cd michigate-app
   npx expo start
   ```

>  **Cierre seguro:** Para detener el sistema, presiona la tecla **`q`** sobre la ventana de video **MichiGate - IA** antes de cerrar las consolas; esto envía la orden de cerrar la compuerta y apagar el LED RGB.

---

##  Flujo de Funcionamiento y Pruebas

1. **Acceso Denegado (Solo gato sin RFID):** Al aparecer un gato frente a la cámara sin haberse registrado un llavero autorizado, el LED RGB enciende en **rojo**, el buzzer emite un pitido de **1 segundo**, el servomotor permanece cerrado y se registra el evento `denegado`.
2. **Acceso Autorizado (RFID válido + Gato):** Al acercar un llavero autorizado al lector RC522 (se abre una ventana de **10 segundos**) y mostrar al gato frente a la cámara, el LED cambia a **verde**, el servomotor gira a posición **abierta** y se guarda la captura y el registro `autorizado` en Firebase.
3. **Cierre Automático:** Una vez que el gato cruza y deja de ser detectado durante **3 segundos**, el servomotor regresa automáticamente a su posición cerrada y el LED se apaga.

---

##  Problemas Presentados y Soluciones

* **Caída de voltaje y falsos contactos en el servomotor:** Durante el armado físico, el servomotor no respondía y el multímetro marcaba entre `0.87 V` y `0.98 V` en lugar de `~4.7 V`. Se detectó que una esquina del ESP32-DevKit estaba ligeramente levantada en la protoboard (causando falso contacto en `VIN`), además de fallos de continuidad y conflicto en el pin de señal original. Se asentó correctamente la placa, se reasignó la señal al **`GPIO 4`**, se utilizaron adaptadores independientes de 5 V y se calibraron los ángulos de giro para evitar topes mecánicos, estabilizando el voltaje en `4.7 V`.
* **Saturación del búfer Wi-Fi en la ESP32-WROVER:** El envío continuo de cuadros `RGB565` sin compresión (`153,600` bytes por frame) saturaba el Wi-Fi de la cámara. Tras probar escala de grises (`GRAYSCALE`) y notar pérdida de precisión en YOLO, se mantuvo el formato a color `RGB565` activando `GrabMode.LATEST` y una pausa de `300 ms` entre envíos, logrando video fluido y estable.
* **Reflejos y saturación lumínica en el sensor OV2640:** La luz directa de focos o el brillo alto de pantallas al hacer pruebas quemaban la imagen en blanco e impedían la detección. Se resolvió inclinando el lente ligeramente hacia abajo fuera de luces directas y reduciendo el brillo de pantalla durante las pruebas.
* **Niveles lógicos y pines SPI del lector RC522:** Se ajustaron los pines SPI en MicroPython, se conectó el módulo estrictamente a `3.3 V` y se ubicó a menos de `2.5 cm` de la superficie de paso en la maqueta.
* **Portabilidad de rutas en Windows y seguridad en Git:** Se configuró la ruta absoluta de Python 3.11 dentro de los scripts `.bat` para evitar errores de variables de entorno (`PATH`) y se excluyó `firebase-key.json` mediante `.gitignore`.

---

##  Trabajo Futuro

* **Transmisión de video en vivo en la App:** Exponer un endpoint MJPEG/JPEG local desde `detectar_gato.py` para visualizar la cámara con los recuadros de YOLO directamente dentro de `michigate-app`.
* **Reconocimiento individual de mascotas:** Entrenar un modelo personalizado sobre YOLOv8 para distinguir entre distintos gatos del mismo hogar sin depender exclusivamente del collar RFID.
* **Respaldo energético:** Incorporar un módulo cargador TP4056 con baterías Li-Ion 18650 para mantener la operatividad ante cortes de energía eléctrica.

---

## 👥 Autores y Créditos

Proyecto desarrollado por el **Equipo 05** para la asignatura de **Sistemas Programables** (Semestre Agosto – Diciembre 2026).

* **Carrera:** Ingeniería en Sistemas Computacionales
* **Institución:** Tecnológico Nacional de México (TecNM) — Instituto Tecnológico de León

---

## 📄 Licencia

Este proyecto fue desarrollado con fines académicos y educativos bajo la licencia **MIT**. Eres libre de usarlo, modificarlo y adaptarlo citando la autoría correspondiente.
