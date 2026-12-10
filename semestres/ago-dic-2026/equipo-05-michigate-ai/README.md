#  ⡞⠳⣄⣀⣠⠞⢷ ֹ۪ MichiGate AI — Sistema Inteligente de Control de Acceso para Mascotas

![ESP32](https://img.shields.io/badge/Hardware-ESP32%20WROVER%20%26%20DevKit-blue?style=flat-square)
![MicroPython](https://img.shields.io/badge/Firmware-MicroPython-yellow?style=flat-square)
![Python](https://img.shields.io/badge/IA%20Server-Python%203.11%20%7C%20YOLOv8-green?style=flat-square)
![MQTT](https://img.shields.io/badge/Protocolo-MQTT%20(Mosquitto)-purple?style=flat-square)
![Firebase](https://img.shields.io/badge/Cloud-Firebase%20Firestore-orange?style=flat-square)
![Expo](https://img.shields.io/badge/App-React%20Native%20%2F%20Expo-000020?style=flat-square)

**MichiGate AI** es un prototipo IoT de control de acceso automatizado para mascotas que combina **identificación por radiofrecuencia (RFID)** con **visión por computadora (YOLOv8)**. A diferencia de las puertas convencionales para mascotas que dependen únicamente de un collar o sensor de proximidad, MichiGate aplica una **doble validación en tiempo real**: la cerradura electromecánica de **solenoide de 12 V** se libera exclusivamente cuando detecta un llavero/collar RFID autorizado **y** confirma visualmente la presencia del gato frente a la cámara.

**Link al video demostrativo en YouTube**
https://youtu.be/Wxtsijrmyqo?si=CmBahX_3Vx5Av03e

---

## Características Principales

- **Doble Validación de Seguridad:** Requiere coincidencia simultánea entre una credencial RFID registrada (ventana activa de 10 segundos) y la detección de clase `cat` mediante YOLOv8.
- **Arquitectura Distribuida en Tiempo Real:** Separación de cargas entre captura de video (ESP32-WROVER), inferencia neuronal (servidor Python) y control de sensores/actuadores (ESP32-DevKit) comunicados por MQTT.
- **Transmisión de Video a Color (`RGB565`):** Envío optimizado de cuadros QVGA (`320×240`) con control de búfer (`GrabMode.LATEST`) e intervalo de 300 ms para evitar saturación en la red Wi-Fi.
- **Cierre Seguro con Sensores de Proximidad e Indicadores Locales:** El solenoide de 12 V se desenergiza y bloquea automáticamente tras validar mediante los sensores ultrasónico (**HC-SR04**) e infrarrojo (**FC-51**) que el gato ya cruzó; cuenta con retroalimentación visual (LED RGB) y sonora (buzzer) para accesos autorizados y denegados.
- **Trazabilidad en la Nube y App Móvil:** Registro automático de eventos (`autorizado` / `denegado`), fecha, hora y capturas de evidencia sincronizados con **Firebase Firestore** y visualizados desde la aplicación móvil en `Interfaz/` (Expo).
- **Automatización de Arranque:** Scripts `.bat` para levantar Mosquitto, el servidor de IA y la aplicación móvil con un solo clic.

---

## Arquitectura del Sistema

```text
┌─────────────────────────┐          MQTT (Wi-Fi)          ┌──────────────────────────┐
│     ESP32-WROVER        │ ─── michigate/cam/frame ─────► │   Broker Mosquitto       │
│  (Cámara OV2640 RGB565) │       (QVGA 320x240)           │   (Puerto 1883 / 9001)   │
└─────────────────────────┘                                └───────┬──────────▲───────┘
                                                                   │          │
┌─────────────────────────┐          MQTT (Wi-Fi)                  │          │
│     ESP32-DevKit        │ ◄── Comandos (Solenoide/LED/Buzzer) ───┘          │
│  • RFID RC522 (SPI)     │ ─── Lectura UID RFID ─────────────────────────────┘
│  • HC-SR04 + FC-51      │                                        │
│  • Relé + Solenoide 12V │                                        ▼
│  • LED RGB & Buzzer     │                                ┌──────────────────────────┐
└─────────────────────────┘                                │   Servidor IA (Python)   │
                                                           │  • OpenCV + YOLOv8n      │
┌─────────────────────────┐                                │  • Lógica Doble Filtro   │
│   App Móvil (Expo Go)   │ ◄── Sincronización Tiempo Real │  • Capturas y Logs       │
│   Historial de Accesos  │      ┌──────────────────┐      └──────────────────────────┘
└─────────────────────────┘      │ Firebase Cloud   │                  │
                                 │   (Firestore)    │ ◄────────────────┘
                                 └──────────────────┘
```

### Tópicos MQTT Utilizados

| Tópico MQTT | Publicador | Suscriptor | Descripción |
| :--- | :--- | :--- | :--- |
| `michigate/cam/frame` | ESP32-WROVER | Servidor IA | Envía el búfer binario en formato `RGB565` (153,600 bytes por frame). |
| `michigate/rfid/uid` | ESP32-DevKit | Servidor IA | Publica el identificador hexadecimal de la tarjeta o llavero leído. |
| `michigate/actuadores` | Servidor IA | ESP32-DevKit | Envía las órdenes de control (`autorizado`, `denegado`, `cerrar`) hacia el relevador del solenoide, LED RGB y buzzer. |

---

## Hardware y Materiales

| Componente | Especificación | Voltaje de Operación | Función en el Sistema |
| :--- | :--- | :--- | :--- |
| **ESP32-WROVER** | Módulo con PSRAM y cámara OV2640 | 5 V (vía USB / `VIN`) | Captura y transmisión continua de video por Wi-Fi. |
| **ESP32-DevKit** | Microcontrolador ESP32 de 30/38 pines | 5 V (vía USB / `VIN`) | Lectura SPI del RFID, monitoreo de sensores y control de actuadores. |
| **Cerradura Solenoide** | Actuador electromecánico lineal | **12 V DC** (fuente externa) | Mecanismo físico de liberación y bloqueo del pestillo de la puerta. |
| **Módulo Relevador** | Relé de 1 canal (`GPIO 13` + resistencia `1 kΩ`) | 5 V (`VIN`) / Lógica 3.3 V | Conmutación aislada (`COM` y `NO`) para energizar el solenoide de 12 V. |
| **Módulo RFID RC522** | Lector MFRC522 (13.56 MHz) + Llaveros (SPI) | **3.3 V estricto** | Identificación de credenciales autorizadas en los pines SPI (`18, 19, 23, 5, 22`). |
| **Sensor Ultrasónico** | HC-SR04 (`GPIO 32` Trigger / `GPIO 14` Echo) | 5 V (`VIN` + divisor de voltaje) | Detección de aproximación y presencia de la mascota en el acceso. |
| **Sensor Infrarrojo** | Módulo óptico FC-51 (`GPIO 27`) | 3.3 V | Barrera de seguridad anti-bloqueo para confirmar que el paso esté despejado. |
| **LED RGB + Resistencias** | Cátodo/Ánodo común + 220 Ω (`GPIO 25, 26, 33`) | 3.3 V (GPIO) | Señalización visual de estado (Verde: autorizado / Rojo: denegado). |
| **Buzzer Activo** | Zumbador piezoeléctrico (`GPIO 21`) | 3.3 V (GPIO) | Alerta sonora ante intentos de acceso denegados. |
| **Alimentación** | Fuentes USB (5 V / 2 A) + Adaptador 12 V DC | 110 V AC $\rightarrow$ 5 V / 12 V DC | Alimentación independiente para lógica de control y potencia del solenoide. |

> **Advertencia de voltaje:** El módulo lector **RFID RC522** funciona exclusivamente a **3.3 V**. Conectarlo a una línea de 5 V dañará el chip de forma permanente. Asimismo, el circuito de potencia de **12 V DC** del solenoide debe mantenerse aislado mediante los contactos `COM` y `NO` del relevador.

---

## Estructura del Repositorio

```text
equipo-05-michigate-ai/
├── HAL/                  # Firmware embebido en MicroPython (esp32_cam/ y esp32_devkit/)
├── Servidor/             # Broker Mosquitto (mosquitto.conf), servidor IA (ia/) y requirements.txt
├── Interfaz/             # Aplicación móvil multiplataforma (React Native + Expo)
├── docs/                 # Documentación técnica y evidencias del proyecto
├── .gitignore            # Exclusión de credenciales privadas (firebase-key.json) y entornos virtuales
└── README.md             # Documentación general, instalación y guía de ejecución
```

---

## Requisitos Previos

- **Sistema Operativo:** Windows 10 / 11 (para uso de los lanzadores `.bat`) o Linux/macOS.
- **Python 3.11:** Para el entorno virtual del servidor de visión artificial.
- **Eclipse Mosquitto:** Broker MQTT instalado (ruta por defecto: `C:\Program Files\mosquitto\mosquitto.exe`).
- **Node.js (LTS) y Expo CLI:** Para ejecutar la aplicación móvil en **Expo Go**.
- **Thonny IDE (o `mpremote`):** Para cargar los scripts en MicroPython dentro de las placas ESP32.

---

## Instalación y Configuración

### 1. Clonar el repositorio
```bash
git clone [https://github.com/angelricardo127/SistemasProgramables.git](https://github.com/angelricardo127/SistemasProgramables.git)
cd SistemasProgramables/semestres/ago-dic-2026/equipo-05-michigate-ai
```

### 2. Configurar el Broker Mosquitto
Asegúrate de que `Servidor/mosquitto.conf` permita conexiones desde la red local en los puertos `1883` (TCP) y `9001` (WebSockets):
```conf
listener 1883 0.0.0.0
allow_anonymous true
```
Verifica la IP local de tu computadora con `ipconfig` (por ejemplo, `192.168.1.11`) y asegúrate de que el firewall de Windows permita el tráfico en el puerto `1883`.

### 3. Instalar dependencias del Servidor de IA y configurar Firebase
1. Entra a la carpeta `Servidor/`, crea un entorno virtual e instala las dependencias desde `requirements.txt`:
   ```bash
   cd Servidor
   python -m venv venv
   venv\Scripts\activate
   pip install -r requirements.txt
   ```
2. Descarga tu archivo de credenciales de cuenta de servicio desde la consola de Firebase, renómbralo a **`firebase-key.json`** y colócalo dentro de `Servidor/ia/`. *(Este archivo está excluido en `.gitignore` y nunca debe subirse al repositorio).*
3. Verifica que `BROKER` en `Servidor/ia/detectar_gato.py` coincida con la IP local de tu servidor.

### 4. Cargar el Firmware en las placas ESP32 (`HAL/`)
1. Abre **Thonny**, selecciona el intérprete **MicroPython (ESP32)** y conecta la **ESP32-WROVER**.
2. Edita las credenciales de red en `HAL/esp32_cam/main.py` (deben corresponder a una red Wi-Fi de **2.4 GHz**):
   ```python
   WIFI_SSID = "TU_RED_WIFI_2.4G"
   WIFI_PASS = "TU_CONTRASEÑA_WIFI"
   BROKER = "192.168.1.11"
   ```
3. Guarda el archivo como `main.py` dentro de la memoria del dispositivo y presiona el botón físico **EN/RST**.
4. Repite el mismo procedimiento con la **ESP32-DevKit** cargando los archivos de `HAL/esp32_devkit/` (`main.py` y `mfrc522.py`) con los UID autorizados de tus llaveros RFID.

### 5. Instalar dependencias de la App Móvil (`Interfaz/`)
```bash
cd Interfaz
npm install
```

---

## Ejecución del Sistema

### Opción A: Arranque Automático en Windows (Recomendado)
1. Conecta ambas placas ESP32 a sus adaptadores de **5 V** y energiza la fuente de **12 V DC** del solenoide; espera 5–10 segundos a que se enlacen al Wi-Fi.
2. Ejecuta el lanzador **`iniciar_michigate.bat`**. El script verificará si Mosquitto está activo en el puerto `1883` y abrirá automáticamente las ventanas del **Servidor IA** y de **Expo**.
3. Escanea el código QR con la app **Expo Go** en tu teléfono (conectado a la misma red Wi-Fi).

### Opción B: Arranque Manual
1. **Terminal 1 (Broker MQTT en `Servidor/`):**
   ```bash
   cd Servidor
   "C:\Program Files\mosquitto\mosquitto.exe" -c mosquitto.conf -v
   ```
2. **Terminal 2 (Servidor IA en `Servidor/ia/`):**
   ```bash
   cd Servidor\ia
   python detectar_gato.py
   ```
3. **Terminal 3 (App Móvil en `Interfaz/`):**
   ```bash
   cd Interfaz
   npx expo start
   ```

> **Cierre seguro:** Para detener el sistema, presiona la tecla **`q`** sobre la ventana de video **MichiGate - IA** antes de cerrar las consolas; esto envía la orden de desenergizar el solenoide y apagar el LED RGB.

---

## Flujo de Funcionamiento y Pruebas

1. **Acceso Denegado (Solo gato sin RFID):** Al aparecer un gato frente a la cámara sin haberse registrado un llavero autorizado, el LED RGB enciende en **rojo**, el buzzer emite un pitido de **1 segundo**, el relevador mantiene desenergizado el **solenoide de 12 V** y se registra el evento `denegado`.
2. **Acceso Autorizado (RFID válido + Gato):** Al acercar un llavero autorizado al lector RC522 (se abre una ventana de **10 segundos**) y mostrar al gato frente a la cámara, el LED cambia a **verde**, el relevador activa el **solenoide de 12 V** retrayendo el pestillo y se guarda la captura junto con el registro `autorizado` en Firebase.
3. **Cierre Automático Seguro:** Una vez que el gato cruza y los sensores **HC-SR04** y **FC-51** confirman que el umbral está libre sin detecciones activas, el relevador corta la alimentación del **solenoide de 12 V** para bloquear nuevamente la puerta y apaga el LED.

---

## Problemas Presentados y Soluciones

- **Fugas de corriente en el relevador y retención del solenoide de 12 V:** Durante las pruebas de potencia, la diferencia de nivel lógico entre los `5 V` de `VIN` y los `3.3 V` del `GPIO 13` provocaba corrientes residuales que mantenían activado el módulo relevador y energizado el solenoide en estado de reposo. Se resolvió configurando el pin en modo de alta impedancia (`Pin.IN`) durante el reposo y conmutando a salida baja (`Pin.OUT` con valor `0`) únicamente al autorizar el paso, añadiendo además una resistencia de `1 kΩ` en la señal de control y asegurando el cableado en serie exclusivamente sobre los terminales `COM` y `NO` del relé (dejando `NC` desconectado).
- **Saturación del búfer Wi-Fi en la ESP32-WROVER:** El envío continuo de cuadros `RGB565` sin compresión (`153,600` bytes por frame) saturaba el Wi-Fi de la cámara. Tras probar escala de grises (`GRAYSCALE`) y notar pérdida de precisión en YOLO, se mantuvo el formato a color `RGB565` activando `GrabMode.LATEST` y una pausa de `300 ms` entre envíos, logrando video fluido y estable.
- **Reflejos y saturación lumínica en el sensor OV2640:** La luz directa de focos o el brillo alto de pantallas al hacer pruebas quemaban la imagen en blanco e impedían la detección. Se resolvió inclinando el lente ligeramente hacia abajo fuera de luces directas y reduciendo el brillo de pantalla durante las pruebas.
- **Niveles lógicos y pines SPI del lector RC522 y HC-SR04:** Se ajustaron los pines SPI en MicroPython alimentando el RC522 estrictamente a `3.3 V` (a menos de `2.5 cm` de la superficie de paso) y se implementó un divisor de voltaje en la línea `Echo` (`GPIO 14`) del sensor ultrasónico HC-SR04 para proteger la entrada de `3.3 V` del ESP32.
- **Portabilidad de rutas en Windows y seguridad en Git:** Se configuró la ruta absoluta de Python 3.11 dentro de los scripts `.bat` para evitar errores de variables de entorno (`PATH`) y se excluyó `firebase-key.json` mediante `.gitignore`.

---

## Trabajo Futuro

- **Transmisión de video en vivo en la App:** Exponer un endpoint MJPEG/JPEG local desde `detectar_gato.py` para visualizar la cámara con los recuadros de YOLO directamente dentro de la aplicación en `Interfaz/`.
- **Reconocimiento individual de mascotas:** Entrenar un modelo personalizado sobre YOLOv8 para distinguir entre distintos gatos del mismo hogar sin depender exclusivamente del collar RFID.
- **Respaldo energético:** Incorporar un banco de respaldo con baterías Li-Ion 18650 y regulación elevadora a 12 V para mantener la operatividad de la cerradura ante cortes de energía eléctrica.

---

## Autores y Créditos

Proyecto desarrollado por el **Equipo 05** para la asignatura de **Sistemas Programables** (Semestre Agosto – Diciembre 2026).

- **Hernández Nava Angel Ricardo 23240358**
- **Herrera Hermosillo Uriel Sebastián 23240359**
- **Carrera:** Ingeniería en Sistemas Computacionales
- **Institución:** Tecnológico Nacional de México (TecNM) — Instituto Tecnológico de León

---

## Licencia

Este proyecto fue desarrollado con fines académicos y educativos bajo la licencia **MIT**. Eres libre de usarlo, modificarlo y adaptarlo citando la autoría correspondiente.
