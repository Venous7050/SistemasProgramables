<p align="center">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="media/logos/banner-oscuro.png">
    <img src="media/logos/banner-claro.png" alt="BikeSafe — Sistema de vigilancia y alarma para bicicletas" width="100%">
  </picture>
</p>

# BikeSafe — Sistema de vigilancia y alarma para bicicletas

<p align="center">
  <img src="https://img.shields.io/badge/estado-concluido-2F6B4F" alt="Estado: concluido">
  <img src="https://img.shields.io/badge/semestre-ago--dic--2026-2F4A6D" alt="Semestre ago-dic 2026">
  <img src="https://img.shields.io/badge/Hall%20of%20Fame-mejor%20video-8A6A1F" alt="Hall of Fame: mejor video">
  <br>
  <img src="https://img.shields.io/badge/ESP32-MicroPython-1E293B" alt="ESP32 MicroPython">
  <img src="https://img.shields.io/badge/IA-YOLOv5s-1E293B" alt="YOLOv5s">
  <img src="https://img.shields.io/badge/MQTT-HMAC--SHA256-1E293B" alt="MQTT firmado">
  <img src="https://img.shields.io/badge/Firebase-Firestore-1E293B" alt="Firestore">
  <img src="https://img.shields.io/badge/Telegram-bot-1E293B" alt="Bot de Telegram">
</p>

<p align="center">
  <a href="https://youtu.be/apiuT5FEq6o"><b>▶ Video (5:45)</b></a> ·
  <a href="docs/BikeSafe_Reporte_final.pdf"><b>Reporte final</b></a> ·
  <a href="#️-arquitectura-del-sistema">Arquitectura</a> ·
  <a href="#️-hardware">Hardware</a> ·
  <a href="#-demostración">Galería</a> ·
  <a href="docs/REVISION.md">Revisiones</a>
</p>

<p align="center">
  <a href="https://youtu.be/apiuT5FEq6o"><img src="https://img.youtube.com/vi/apiuT5FEq6o/maxresdefault.jpg" width="80%" alt="Ver el video demostrativo de BikeSafe en YouTube"></a>
  <br><sub><b>Video demostrativo (5:45)</b> · clic en la imagen para verlo en YouTube</sub>
</p>

<p align="center">
  <img src="media/portada-prototipo.jpg" width="100%" alt="BikeSafe montado en la bicicleta: vista lateral, detalle de la caja y carcasa con el LED verde">
  <br><sub><b>Prototipo final</b> · sujeto al cuadro con abrazaderas · carcasa impresa en 3D (PETG)</sub>
</p>

> **Semestre:** ago-dic-2026
> **Materia:** Sistemas Programables — ISC TecNM León
> **Equipo:** 13 · Horario 10
> **Integrantes:**

| Nombre | Matrícula | Rol | GitHub |
|--------|-----------|-----|--------|
| Oscar Sandoval Cabrera | 23240457 | 🔧 Firmware ESP32 · 🧠 Servidor Python/IA · ☁️ Firebase/Interfaz | [@Sand027](https://github.com/Sand027) |
| Diego Josué Talamantes Santiago | 23240355 | 🔩 Hardware/Carcasa/Montaje · 📝 Documentación | [@josuegoku2203-creator](https://github.com/josuegoku2203-creator) |

> 📋 **Revisiones de la maestra:** cada observación y lo que se cambió está en [docs/REVISION.md](docs/REVISION.md).

---

## 📑 Contenido

| | | |
|---|---|---|
| [📌 Descripción general](#-descripción-general) | [🛠️ Hardware](#️-hardware) | [📱 Bot de Telegram](#-bot-de-telegram-componente-no-convencional) |
| [🏗️ Arquitectura](#️-arquitectura-del-sistema) | [💻 Software y firmware](#-software-y-firmware) | [🔥 Esquema Firebase](#-esquema-firebase) |
| [🔒 Seguridad y privacidad](#-seguridad-y-privacidad-de-las-fotos) | [🧠 Inteligencia artificial](#-inteligencia-artificial) | [⚠️ Retos técnicos](#️-retos-técnicos-encontrados) |
| [🎥 Demostración y galería](#-demostración) | [📋 Tabla HAL](#-hal--hardware-abstraction-layer) | [🙏 Créditos](#-créditos-y-agradecimientos) |

---

## 📌 Descripción General

**BikeSafe es un sistema de vigilancia y alarma** que se sujeta al cuadro de la bicicleta. **No traba la bici:** lo que hace es vigilarla, distinguir un roce de un intento de robo, tomar fotos del sospechoso y avisarle al dueño al celular en segundos.

- **¿A quién ayuda?** A estudiantes y trabajadores que dejan su bici en bici-estacionamientos públicos (escuela, trabajo, centro), donde los robos son frecuentes.
- **¿Qué problema resuelve?** Con un seguro común, el dueño se entera del robo cuando regresa. BikeSafe avisa **mientras** pasa, con sirena, luz, fotos y mensaje de Telegram.
- **¿Qué lo hace diferente?**
  - **Reconoce al dueño con su tarjeta RFID:** la pasa frente a la caja para armar o desarmar. Si alguien pasa una tarjeta que no es la suya, **pita, toma foto y avisa**.
  - **Bot de Telegram** (componente no convencional): controla todo desde el celular, sin instalar ninguna app.
  - **Alarma de dos niveles**, para no sonar con cada roce.
  - **IA (YOLOv5)** que confirma si hay una persona en la foto.
  - **Privacidad:** cuando está desarmado, un **obturador movido por el servo tapa la cámara**, y las fotos viajan **cifradas** por internet.
  - **Todas las decisiones se toman en la ESP32**: funciona aunque la laptop esté apagada.

### Cómo se usa

1. El dueño **sujeta la caja al cuadro** con las abrazaderas.
2. **Pasa su tarjeta RFID** (o toca **Armar** en Telegram). El servo **destapa la cámara**, el LED verde queda fijo y empieza a **VIGILAR**.
3. Si alguien mueve la bici, se acerca mucho, abre la caja o pasa tarjetas ajenas, BikeSafe **pita, prende luz, toma fotos y le manda todo al dueño**.
4. Al regresar, **pasa su tarjeta** (o toca **Desarmar**). El servo **vuelve a tapar la cámara** y el LED regresa a verde.

### Alcance y límites (honestos)

| Sí hace | No pretende |
|---|---|
| Detectar el intento de robo en segundos y avisar con sirena, luz, fotos y Telegram | Impedir físicamente el robo: no traba la bici, por eso recomendamos usarlo junto con un seguro (cadena o U-lock) |
| Reconocer al dueño por su tarjeta RFID y reaccionar ante tarjetas desconocidas | Resistir que alguien rompa la caja a golpes: si lo hacen, ya sonó la alarma y llegaron las fotos |
| Disuadir: sirena de 60 s, luz roja y evidencia fotográfica | Funcionar sin energía. Con una powerbank de 10 000 mAh dura ~10–12 h vigilando |

La caja se sujeta al cuadro con una **abrazadera sin fin (tipo gusano) de acero inoxidable** con almohadilla de hule. El **sensor magnético (reed switch)** detecta si alguien **abre la caja** para desconectarla (anti-sabotaje).

---

## 🏗️ Arquitectura del Sistema

![Arquitectura del sistema](hardware/arquitectura.png)

- **ESP32 normal (el cerebro):** lee los 3 sensores (acelerómetro, ultrasónico y RFID) y los 2 de apoyo (tapa y cable), ejecuta la máquina de estados y la **alarma de 2 niveles**, mueve los 3 actuadores y **decide qué hacer con lo que reporta la IA**. Rechaza cualquier mensaje MQTT que no venga firmado (HMAC-SHA256).
- **Freenove ESP32-WROVER (el fotógrafo):** toma las fotos que le pide la ESP32 por UART, las manda a Telegram por HTTPS y al servidor **cifradas** por MQTT. También atiende el **bot de Telegram** y le pasa los botones a la ESP32 como `CMD|armar`.
- **Servidor Python (laptop):** descifra cada foto, la pasa por **YOLOv5** (detección de personas) y **solo informa** el resultado firmado a la ESP32. Guarda todo en Firestore y **escucha en tiempo real** los comandos del dashboard.
- **Dashboard web:** inicia sesión con Google, muestra todo en vivo (`onSnapshot`) y tiene botones de control que se escriben en Firestore.

### Máquina de estados

![Máquina de estados](hardware/maquina-estados.png)

| Estado | LED | Cámara | Qué pasa |
|---|---|---|---|
| **DESARMADO** | Verde parpadeando | **Tapada** por el obturador | El dueño está con su bici. Una tarjeta ajena solo pita |
| **VIGILANDO** | Verde fijo | Destapada | Revisa los sensores. Un toque = **aviso** (verde + rojo + foto); varios toques, inclinación, caja abierta o 3 tarjetas ajenas = **ALARMA** |
| **ALARMA** | Rojo parpadeando | Destapada | Sirena 60 s y ráfaga de 3 fotos. Se calla con **Silenciar** o sola al minuto, y regresa a VIGILANDO |

### ¿Qué pasa si se apaga la laptop?

Nada grave. La alarma, la sirena, el RFID, las fotos y el bot de Telegram viven en las **dos placas**. Sin laptop solo se pierde la confirmación de la IA y el historial en Firebase. Si se cae el internet, BikeSafe sigue vigilando y sonando, y las alertas se guardan y se mandan cuando vuelve la conexión.

### Tópicos MQTT

| Tópico | Dirección | Descripción |
|--------|-----------|-------------|
| `bikesafe/sensor/distancia` | ESP32 → Broker | Distancia del HC-SR04 (cm, mediana de 3) |
| `bikesafe/sensor/movimiento` | ESP32 → Broker | Cambio de aceleración del MPU6050 (g) |
| `bikesafe/sensor/inclinacion` | ESP32 → Broker | Inclinación de la bici (°) |
| `bikesafe/sensor/tapa` | ESP32 → Broker | Reed switch de la tapa: `CERRADA` / `ABIERTA` |
| `bikesafe/sensores` | ESP32 → Broker | Todas las lecturas en JSON (cada 2 s), con el color del LED y el obturador |
| `bikesafe/estado` | ESP32 → Broker | `DESARMADO` / `VIGILANDO` / `ALARMA` (retenido) |
| `bikesafe/conexion` | ESP32 → Broker | `online`; `offline` lo publica el broker si la ESP32 se cae (*last will*) |
| `bikesafe/alerta` | ESP32 → Broker | Texto de cada aviso o robo |
| `bikesafe/evento` | ESP32 → Broker | JSON de cada cambio de estado, comando, tarjeta y origen (historial) |
| `bikesafe/cam/info` · `bikesafe/cam/frame` | Freenove → Broker | **Cifrados** (AES-256 + HMAC): nivel/motivo y foto JPEG 320×240 |
| `bikesafe/ia/resultado` | Servidor → ESP32 | **Firmado.** `{"clase", "conf", "personas"}`: la ESP32 decide |
| `bikesafe/cmd` | Servidor → ESP32 | **Firmado.** `armar` · `desarmar` · `silenciar` · `foto` · `buscar` |
| `bikesafe/servo/cmd` | Broker → ESP32 | Actuador 1 (firmado): `tapar` / `destapar` |
| `bikesafe/buzzer/cmd` | Broker → ESP32 | Actuador 2 (firmado): `pitido` / `sirena_off` |
| `bikesafe/led/cmd` | Broker → ESP32 | Actuador 3 (firmado): `alerta` / `normal` / `<color>` |

**¿Por qué firmar?** `broker.hivemq.com` es público, así que cualquiera que adivine el tópico podría publicar `desarmar`. Por eso cada mensaje hacia la ESP32 va como `orden|contador|firma`, donde la firma es HMAC-SHA256 con una clave que **nunca viaja por la red** ([firma.py](firmware/esp32/firma.py)). Sin la clave, la firma no sirve. Y como el contador siempre crece y se guarda en la flash, un mensaje grabado y repetido también se rechaza.

---

## 🔒 Seguridad y privacidad de las fotos

**Pregunta de la revisión:** *¿las fotos viajan por un broker público? ¿cómo se protege la privacidad?*

**Antes sí viajaban abiertas** por `broker.hivemq.com`: cualquiera suscrito a `bikesafe/cam/frame` podía verlas. Ahora:

| Medida | Qué protege | Dónde |
|---|---|---|
| **Fotos cifradas** antes de salir de la Freenove: AES-256-CBC con IV aleatorio + HMAC-SHA256 (*encrypt-then-MAC*). Formato `BS1 + IV + datos + firma` | Alguien suscrito al broker solo ve bytes al azar. Si alguien modifica la foto, el servidor la descarta | [firmware/camara/cifrado.py](firmware/camara/cifrado.py) · `servidor/mqtt_bridge.py` |
| **La clave nunca viaja:** de `MQTT_CLAVE` se derivan dos claves distintas (una para cifrar y otra para firmar) | Sin la clave no se puede ni ver ni falsificar | `config.py` de cada placa (no se suben) |
| **Si no hay clave, no publica** | Un error de configuración no deja fotos abiertas | `publicar_frame()` en la Freenove |
| **Obturador:** desarmado, el servo **tapa la lente** con una pestaña | La cámara no graba al dueño ni a la gente que pasa cuando no hace falta | `Obturador` en [hal/actuadores.py](firmware/esp32/hal/actuadores.py) |
| **Telegram por HTTPS** y solo al `TELEGRAM_CHAT_ID` del dueño | Nadie más recibe las fotos | [firmware/camara/telegram.py](firmware/camara/telegram.py) |
| **Servidor web de la cámara apagado** (`USAR_WEB = False`) | Nadie de la misma red WiFi puede ver la cámara en vivo | `config.example.py` de la Freenove |
| **Firestore cerrado:** solo Oscar y Diego leen, con sesión de Google | Las miniaturas de la IA no son públicas | [interfaz/firestore.rules](interfaz/firestore.rules) |
| **Fotos solo cuando hay un evento** (aviso, robo o foto pedida), no video continuo | Se guarda lo mínimo necesario | `main.py` de la ESP32 |

Esto se comprueba en la prueba de punta a punta: el frame que pasa por el broker empieza con `BS1` (no con `FF D8` de un JPEG), con otra clave no se puede descifrar y el servidor sí lo descifra y lo analiza.

---

## 🛠️ Hardware

### Sensores y actuadores (3 + 3)

| # | Componente | Tipo | Función en BikeSafe |
|---|-----------|------|------|
| 1 | Acelerómetro MPU6050 | **Sensor 1** | Detecta toques, forcejeo e inclinación de la bici |
| 2 | Ultrasónico HC-SR04 | **Sensor 2** | Detecta a alguien parado junto a la bici (< 50 cm por 3 s) |
| 3 | Lector RFID RC522 (prestado por la maestra) + tarjeta y llavero | **Sensor 3** | Reconoce al dueño para armar y desarmar; cuenta tarjetas ajenas |
| 4 | Servo SG90 | **Actuador 1** | **Obturador de privacidad:** tapa la cámara desarmado y la destapa al vigilar |
| 5 | Buzzer | **Actuador 2** | Pitidos de confirmación y sirena de alarma |
| 6 | LED verde + LED rojo (220 Ω c/u) | **Actuador 3** | Muestra el estado: verde parpadeando = desarmado, verde fijo = vigilando, rojo = alarma, los dos = aviso. *El código también soporta un LED RGB (`USAR_LED_RGB = True`, azul en GPIO2); no lo conseguimos para la entrega* |
| — | Reed switch + imán | Apoyo | Detecta si abren la tapa de la caja |
| — | Freenove ESP32-WROVER (cámara GC0308) | Cámara | Toma las fotos y atiende el bot |

### Costos

| # | Componente | Cant. | Costo MXN | Origen |
|---|-----------|------|-----------|--------|
| 1 | ESP32 DevKit (WROOM-32) | 1 | $120 | Kit ESP32 propio |
| 2 | Freenove ESP32-WROVER con cámara GC0308 | 1 | $420 | Compra |
| 3 | MPU6050, HC-SR04, servo SG90, buzzer, LEDs | 1 c/u | $170* | Préstamo de la maestra |
| 4 | RFID RC522 + tarjeta y llavero | 1 | $80* | Préstamo de la maestra |
| 5 | Reed switch + imán | 1 | $25 | Compra |
| 7 | Divisor 1 kΩ/2 kΩ, capacitores 1000 µF, 470 µF y 2 × 104 | — | $31 | Compra |
| 8 | Protoboard, cable rígido, cinchos y cinta doble cara | — | $25 | Kit + compra |
| 9 | Carcasa impresa en 3D (PETG) | 1 | $150 | Impresión con Gael |
| 10 | Abrazadera sin fin inoxidable + almohadilla de hule | 1 | $40 | Compra |
| 11 | Powerbank USB + cable "Y" | 1 | $0 | Propia |
| | **Gastado por el equipo** (2, 5, 7, 8, 9, 10) | | **$691** | |
| | **Costo total del prototipo** (con kit y préstamos) | | **$1,061** | |

\* Precio de referencia en tiendas en línea de México. No lo pagamos: es préstamo.

> **Sobre el límite de $800:** lo que el equipo gastó ($691) entra en el presupuesto. El costo total lo rebasa por la Freenove ($420). La elegimos porque se programa directo por USB-C y trae PSRAM para las fotos; la ESP32-CAM común es más barata, pero necesita una base programadora aparte.

### Montaje y diagrama de conexiones

> **Decisión honesta sobre el montaje:** la maestra pidió pasar el circuito a placa perforada soldada por la vibración de la bici. **Por tiempo, la versión que se entrega sigue en protoboard**, montada para aguantar la vibración lo más posible:
> - protoboard **pegada dentro de la caja**, con los cables que salen **amarrados con cinchos**;
> - **cable rígido cortado a medida** en lugar de jumpers largos;
> - el RC522 y los módulos con **jumpers hembra-macho directos**, **sin unir dos jumpers entre sí** (eso fue lo que falló con el primer RC522 y con el servo).
>
> El diseño de la placa perforada y el procedimiento de soldadura quedan listos como **siguiente paso** en [docs/SOLDADURA.md](docs/SOLDADURA.md); la lista de conexiones es la misma.

![Placa perforada (diseño para la versión soldada)](hardware/placa-perforada.png)

| Más diagramas | |
|---|---|
| [Protoboard (versión anterior, sin RFID)](hardware/protoboard-sin-rfid.png) | [Alimentación y rieles](hardware/energia.png) |
| [Diagrama de bloques](hardware/bloques.png) | [Diagrama de conexiones anterior](hardware/diagrama-sin-rfid.png) |

### Carcasa impresa en 3D

![Carcasa BikeSafe](hardware/carcasa-3d/render_frente.png)

Caja de PETG (181 × 146 × 75 mm armada) diseñada en OpenSCAD y paramétrica. Tiene orificios para el HC-SR04, el LED y el buzzer en la pared frontal, una ventana para la cámara en la tapa (con el obturador del servo por dentro), una ranura para el USB, y la tapa va con 4 tornillos. Archivos en [`hardware/carcasa-3d/`](hardware/carcasa-3d/).

---

## 💻 Software y Firmware

```
equipo-13-bikesafe/
├── firmware/
│   ├── esp32/        ← ESP32 cerebro: main.py, red.py, firma.py, config.example.py, hal/, lib/mfrc522.py
│   ├── camara/       ← Freenove: main.py, telegram.py (bot), cifrado.py, config.example.py
│   └── pruebas/      ← una prueba por pieza (e02_servo.py … e14_tapa_reed.py, diag_rfid.py)
├── servidor/         ← mqtt_bridge.py, ia/detector.py (YOLOv5), nube.py, simular_placas.py
├── interfaz/         ← dashboard (index.html), reglas de Firestore y de Realtime DB, bot-telegram.md
├── hardware/         ← arquitectura, estados, placa perforada y carcasa-3d/
├── media/            ← fotos del prototipo y evidencias
├── pruebas_pc/       ← simulación de las placas y prueba de punta a punta (ver LEEME.md)
└── docs/             ← BikeSafe_Reporte_final.pdf, REVISION.md, SOLDADURA.md, DEMO.md e infografía
```

### Cómo ejecutar el sistema completo

**1. Firmware (Thonny).** Cada placa tiene un `config.example.py`: cópienlo como `config.py` y llénenlo. Los `config.py` reales **no se suben** (están en `.gitignore`).
- **ESP32 normal (COM8):** subir `main.py`, `red.py`, `firma.py`, `config.py` y las carpetas `hal/` y `lib/`. En `TARJETAS_DUENO` va el UID de la tarjeta del dueño (lo imprime `pruebas/e10_rfid.py`). Si sale `MQTT: este firmware no trae umqtt`: `import mip; mip.install("umqtt.simple")`.
- **Freenove (COM7, "SPIRAM"):** MicroPython **con cámara** (`mpy_cam-…-ESP32_GENERIC-SPIRAM`). Subir `main.py`, `telegram.py`, `cifrado.py` y `config.py` (WiFi, token y chat_id del bot).
- **Clave MQTT:** el mismo texto en `MQTT_CLAVE` del `config.py` de **las dos placas** y en `servidor/clave_mqtt.txt`.

**2. Servidor + dashboard** (doble clic en `INICIAR_DEMO.bat`, o a mano):
```bash
pip install -r servidor/requirements.txt
cd servidor && python mqtt_bridge.py          # IA + Firebase + escucha de comandos
cd interfaz && python -m http.server 8000     # dashboard en http://localhost:8000
```
Sin placas: `python simular_placas.py ../media/ia-deteccion-persona.jpg`. Con `?demo=1`, el dashboard muestra datos de ejemplo.

### Librerías ESP32 (MicroPython — corren en la placa)

| Librería | Uso |
|---------|-----|
| `umqtt.simple` | MQTT con *last will* (`offline`) y ping cada 15 s |
| `machine` | GPIO, PWM (servo, buzzer), I2C (MPU6050), SPI (RC522), UART (enlace entre placas), WDT |
| `mfrc522` (en `lib/`) | Lector RFID RC522 por SPI |
| `network` | WiFi con reintentos y escaneo de redes |
| `hashlib` + `binascii` | HMAC-SHA256 escrito a mano en `firma.py` (MicroPython no trae `hmac`) |
| `cryptolib` + `os.urandom` | AES-256-CBC para cifrar las fotos (Freenove) |
| `camera` + `jpeg` | Cámara GC0308 y conversión a JPEG (firmware `micropython-camera-API`) |
| `ssl` + `socket` | Bot de Telegram por HTTPS (`sendMessage`, `sendPhoto`, `getUpdates`) |

### Librerías servidor Python (corren en la PC)

| Librería | Versión | Uso |
|---------|---------|-----|
| paho-mqtt | ≥ 2.0 | Cliente MQTT del servidor |
| opencv-python | ≥ 4.8 (probado en 5.0) | `cv2.dnn` para correr YOLOv5 (ONNX) |
| numpy | ≥ 1.24 | Manejo de la imagen |
| cryptography | ≥ 41 | Descifrar las fotos (AES-256-CBC + HMAC) |
| firebase-admin | ≥ 6.0 | Escritura en Firestore y escucha `on_snapshot` |

---

## 🧠 Inteligencia Artificial

- **Modelo:** **YOLOv5s** entrenado en COCO (`servidor/ia/modelos/yolov5s.onnx`, 14 MB), corriendo con `cv2.dnn`, sin PyTorch.
- **Qué detecta:** **personas** (clase 0 de COCO), aunque solo se vea el cuerpo, un brazo o la cabeza de lado. Antes usábamos YuNet, que solo detectaba **caras**: alguien de espaldas o con gorra no salía. La cámara ve hacia arriba por la ventana de la tapa, así que la foto se prueba girada 0°/90°/180°/270° y se aplica **NMS** más un filtro de cajas contenidas, para no contar dos veces a la misma persona.
- **¿Por qué YOLO y no MobileNet-SSD?** OpenCV 5 (el que tenemos en la laptop) **ya no lee modelos Caffe** (`readNetFromCaffe` no existe). YOLOv5 en ONNX funciona igual en OpenCV 4.8 y 5.
- **Cómo toma decisiones:** el servidor **solo informa** `{"clase": "persona", "conf": 0.58, "personas": 1}` firmado. La **ESP32 decide** con su propia regla (`config.py`):

| Situación (VIGILANDO) | Decisión de la ESP32 |
|---|---|
| `conf` < 45 % | Se ignora |
| Persona ≥ 45 % | **Aviso:** 3 pitidos, LEDs verde y rojo juntos (aviso) y Telegram "🤖 la IA confirmó una persona (58 %)" |
| 2ª persona en 2 min **y** la bici se movió | **ROBO:** sirena, LED rojo y ráfaga de fotos |

- **Confianza mínima aceptada:** 45 % (`IA_CONFIANZA_MINIMA` en la ESP32 y `CONFIANZA_MINIMA` en el servidor).
- **Pruebas con 11 fotos reales de nuestra cámara:** 5 se detectaron como persona, entre 51 y 71 %. Una de ellas solo muestra una **mano**, que YuNet no habría detectado. Las 4 sin nadie dieron 0 %. En 2 fotos la cara apenas asoma en una orilla y quedaron debajo del umbral (39 % y 0 %): es la limitación de una cámara de 320×240 que ve hacia arriba. Tarda ~0.6 s por foto con los 4 giros.

![YOLO detectando una persona](media/ia-yolo-persona.jpg)

---

## 🎥 Demostración

**Video demostrativo (YouTube, no listado, 5:45):** https://youtu.be/apiuT5FEq6o

**Reporte técnico final (PDF):** [docs/BikeSafe_Reporte_final.pdf](docs/BikeSafe_Reporte_final.pdf) · Guion: [docs/DEMO.md](docs/DEMO.md)

### Prototipo final montado en la bici

| Vista lateral | Detalle de la caja | Tres cuartos |
|---|---|---|
| ![lateral](media/prototipo-final-bici-lateral.jpg) | ![detalle](media/prototipo-final-bici-detalle.jpg) | ![3/4](media/prototipo-final-bici-3cuartos.jpg) |

| Carcasa armada (LED verde = desarmado) | Tapa: cámara con obturador (servo) | Lector RFID RC522 |
|---|---|---|
| ![carcasa](media/carcasa-armada-led-verde.jpg) | ![tapa](media/tapa-camara-obturador-servo.jpg) | ![rfid](media/lector-rfid-rc522.jpg) |

### Uso: el dueño arma y desarma con su tarjeta

| Tarjeta en la bici | Tarjeta + aviso en Telegram | Telegram: "DESARMADO, bienvenido" |
|---|---|---|
| ![desarmar](media/rfid-desarmar-en-bici.jpg) | ![telegram](media/rfid-tarjeta-y-telegram.jpg) | ![desarmado](media/telegram-desarmado-con-tarjeta.jpg) |

### Prueba en vivo: sensor → IA → actuador

| Alertas en Telegram | Dashboard en ALARMA | Fotos analizadas por YOLOv5 |
|---|---|---|
| ![alertas](media/telegram-alertas-en-vivo.jpg) | ![alarma](media/dashboard-alarma-en-vivo.jpg) | ![ia](media/dashboard-ia-fotos-analizadas-2.jpg) |

| Dashboard: comandos firmados enviados | Dashboard: de vuelta a DESARMADO |
|---|---|
| ![comandos](media/dashboard-comandos-en-vivo.jpg) | ![desarmado](media/dashboard-desarmado.jpg) |

### Proceso de armado

| Pruebas en protoboard (antes de meterla a la caja) | Interior de la caja |
|---|---|
| ![protoboard](media/montaje-protoboard-pruebas.jpg) | ![interior](media/interior-caja-armado.jpg) |

### Versión anterior (antes de la revisión del 25 de noviembre)

| Prototipo (frente) | Interior con Dupont | En operación | Telegram: cable cortado |
|---|---|---|---|
| ![frontal](media/prototipo-frontal.jpg) | ![interna](media/prototipo-interno-dupont.jpg) | ![operacion](media/sistema-operacion.jpg) | ![telegram](media/telegram-demo-cable-cortado.jpg) |

> La foto del interior es de la versión anterior, con Dupont sueltos (lo que observó la maestra). En la versión final la protoboard va fija dentro de la caja, con cable rígido y cinchos (ver *Montaje*).

---

## 📋 HAL — Hardware Abstraction Layer

| # | Componente | Pin ESP32 | Tópico MQTT | Unidad | Rango válido |
|---|-----------|-----------|-------------|--------|-------------|
| 1 | MPU6050 (movimiento) | I2C SDA GPIO21 · SCL GPIO22 | `bikesafe/sensor/movimiento` | g | 0 – 2 (toque > 0.18) |
| 1b | MPU6050 (inclinación) | I2C SDA GPIO21 · SCL GPIO22 | `bikesafe/sensor/inclinacion` | ° | 0 – 180 (robo > 25° por 1.2 s) |
| 2 | HC-SR04 (ultrasónico) | TRIG GPIO26 · ECHO GPIO27 (divisor 1 kΩ/2 kΩ) | `bikesafe/sensor/distancia` | cm | 2 – 400 (presencia < 50 por 3 s) |
| 3 | RFID RC522 | SPI (VSPI): SCK GPIO18 · MOSI GPIO23 · MISO GPIO19 · SDA GPIO5 · RST GPIO4 · **3.3 V** | `bikesafe/evento` (tipo `rfid`) | UID | 4 bytes en hex (`TARJETAS_DUENO`) |
| 3b | Reed switch (tapa) | GPIO15 (pull-up interno) | `bikesafe/sensor/tapa` | — | `CERRADA` / `ABIERTA` (robo si abre > 0.5 s vigilando) |
| 4 | Servo SG90 (obturador) | GPIO13 (PWM 50 Hz) | `bikesafe/servo/cmd` | ° | 0 (tapado) – 90 (destapado) |
| 5 | Buzzer | GPIO25 | `bikesafe/buzzer/cmd` | — | `pitido` / `sirena_off` |
| 6 | LED verde + LED rojo | Verde GPIO32 · Rojo GPIO33 (220 Ω c/u) | `bikesafe/led/cmd` | color | verde parpadeando = desarmado · verde fijo = vigilando · rojo parpadeando = alarma · verde + rojo = aviso. (Con LED RGB: B en GPIO2) |
| 7 | Freenove ESP32-WROVER | UART: TX2 GPIO17 → GPIO33 · RX2 GPIO16 ← GPIO32 | `bikesafe/cam/frame` | JPEG cifrado | 320 × 240 |

> **Cambio de pines por el RFID:** el RC522 usa el bus SPI por hardware (VSPI: 18, 19, 23), donde antes estaban el reed (18) y el azul del LED (19). El reed se movió a **GPIO15** y el azul a **GPIO2**. Los dos son *strapping pins*, pero no estorban: el reed lleva pull-up y el LED solo enciende cuando el programa ya arrancó.

### Pines de la Freenove (placa de la cámara)

| Grupo | Pines de la Freenove | Va a | Notas |
|------|----------------------|------|-------|
| **Enlace con la ESP32** (UART 9600) | **GPIO33** = RX · **GPIO32** = TX | TX2 (17) · RX2 (16) de la ESP32 | Cruzados |
| | **GND** | Riel GND | **Obligatorio:** sin GND común no se entienden |
| **Alimentación** | **USB-C** (5 V) | Powerbank (cable "Y") | Tomar 5 V del riel de la ESP32 no alcanza |
| **Cámara** (fijos) | D0–D7: 4, 5, 18, 19, 36, 39, 34, 35 · VSYNC 25 · HREF 23 · PCLK 22 · XCLK 21 · SDA 26 · SCL 27 | Cable plano | No conectar nada más aquí |

---

## 📱 Bot de Telegram (componente no convencional)

El **bot de Telegram** es el componente no convencional del proyecto: convierte el celular del dueño en el control y la pantalla de BikeSafe sin programar ninguna app.

| Botón | Qué hace |
|---|---|
| **Armar** | Empieza a vigilar, solo si la tapa de la caja está cerrada |
| **Desarmar** | Pregunta **"¿Seguro?"** (Sí, desarmar / No, válido 30 s) y deja de vigilar |
| **Foto** | Foto en ese momento (si está desarmado, destapa la cámara 6 s) |
| **Estado** | Estado, cámara, tapa, cable, distancia, inclinación, última IA, RFID, conexión, avisos y robos |
| **Buscar** | Suena 5 s con los LEDs parpadeando para encontrar la bici |
| **Silenciar** | Calla la sirena; sigue vigilando |

Solo obedece al `TELEGRAM_CHAT_ID` del dueño, y si un extraño le escribe, **le avisa al dueño**. Si alguien desarma desde el dashboard, el dueño recibe "👋 DESARMADO (desde dashboard)". Más detalle en [interfaz/bot-telegram.md](interfaz/bot-telegram.md).

---

## 🔥 Esquema Firebase

Cloud Firestore en **las dos direcciones**:
- **Guarda:** el servidor escribe lecturas, alertas, eventos, decisiones de la IA y el estado actual.
- **Escucha en tiempo real:** el dashboard usa `onSnapshot` en 6 consultas y se actualiza solo. El servidor usa `on_snapshot` sobre `comandos`: cuando alguien pica un botón del dashboard, en menos de 1 s lo firma y se lo manda a la ESP32. Además marca el comando como `enviado`, `caducado` (> 60 s) o `rechazado`, y el dashboard ve ese cambio en vivo.

```
proyectos/bikesafe/
  lecturas/{id}     distancia, movimiento, inclinacion, tapa, obturador, luz, estado, ts
  alertas/{id}      texto, estado, ts
  eventos/{id}      tipo (estado|comando|conexion|tapa|rfid), detalle, origen, estado, ts
  eventos_ia/{id}   deteccion, confianza, personas, modelo, giro, nivel, motivo, imagen (JPEG base64), ts
  comandos/{id}     cmd (armar|desarmar|silenciar|foto|buscar|pitido|led_prueba), uid, nombre, creado
                    estado: pendiente → enviado / caducado / rechazado, nota, procesado  ← lo marca el servidor
  estado/actual     estado, conexion (LWT), servidor, tapa, obturador, luz, distancia, ultima_ia, ultima_alerta, actualizado
```

**Reglas (nada público)** — [`interfaz/firestore.rules`](interfaz/firestore.rules):
- **Leer:** solo los UID de Oscar y Diego, con sesión de Google.
- **Escribir desde el navegador:** solo **crear** un comando de la lista permitida, con su propio `uid`, estado `pendiente`, hora del servidor y sin campos extra. No se puede editar ni borrar nada.
- **Todo lo demás lo escribe solo el servidor** (llave de servicio). Cualquier otra ruta está cerrada.
- **Realtime Database:** el proyecto **no la usa ni la tiene creada** (no existe ningún `".read": true`). Si algún día se crea, [`interfaz/database.rules.json`](interfaz/database.rules.json) la deja cerrada.

![Reglas publicadas](media/firestore-reglas-publicadas.jpg)

![Dashboard v2](media/dashboard-v2-demo.png)

---

## 💳 RFID: qué falló la primera vez y cómo se resolvió

**Pregunta de la revisión:** *explicar con evidencia qué falló del RFID.*

En la primera versión el equipo compró un **RC522** para armar y desarmar con llavero. **Nunca respondió.** Esto fue lo que medimos (11 al 19 de noviembre):

| Prueba | Resultado | Qué significa |
|---|---|---|
| Al conectarlo | El LED rojo del módulo prendía | Le llegaba corriente |
| Primera soldadura de los headers | Un **puente de estaño** hacía corto entre 3.3 V y GND | Se calentó el módulo; se quitó el puente |
| `pruebas/e10_rfid.py` (leer la versión del chip, registro `0x37`) | `0x00` / `0xFF` siempre | Nadie contestaba en el bus SPI |
| `pruebas/diag_rfid.py`, parte 1 (MISO con pull-up y pull-down) | MISO **"al aire"**: seguía al pull-up y al pull-down | El chip nunca maneja la línea de datos de regreso |
| `diag_rfid.py`, parte 2: **8 combinaciones** (SPI por hardware y por software, 3 velocidades, MOSI/MISO invertidos) | Ninguna funcionó: `0x00`, `0xFF` o `0xEE` | No era un problema de configuración del código |
| Multímetro en MOSI con la ESP32 mandando 3.3 V | Solo **0.48 V** en la patita del RC522 | Unión floja del jumper hembra-macho en la protoboard |
| Cambio de jumpers y de pines (MOSI → D15, SDA → D2) | Seguía en `0x00` / `0xFF` | Lo más probable: el chip quedó dañado por el corto |

**Decisión de entonces:** por tiempo, el control se pasó al **bot de Telegram** y el RFID se quitó del código (`USAR_RFID = False`).

**Ahora:** la maestra nos prestó un **RC522 que sí funciona**, y el RFID volvió como **sensor 3**: reconoce al dueño. Va conectado con **jumpers hembra-macho directos** (sin unir jumpers entre sí, que fue la falla de la primera vez) y usa el **SPI por hardware** (VSPI). Por eso el reed y el azul del LED cambiaron de pin. El firmware revisa la versión del chip al arrancar: si contesta `0x00`/`0xFF`, avisa por Telegram y BikeSafe sigue funcionando con el bot y el dashboard.

> 📷 El RC522 prestado conectado en la protoboard: [`media/lector-rfid-rc522.jpg`](media/lector-rfid-rc522.jpg) y [`media/montaje-protoboard-pruebas.jpg`](media/montaje-protoboard-pruebas.jpg).

---

## ⚠️ Retos técnicos encontrados

1. **La cámara GC0308 no genera JPEG por hardware** (`ESP_ERR_NOT_SUPPORTED`). Se captura en RGB565 y se convierte con el módulo `jpeg` (`RGB565_BE`, reloj de 10 MHz).
2. **El servo no se movía:** un **jumper roto por dentro** (0.1–0.5 V en vez de 5 V). Por eso ya no se unen jumpers entre sí y los cables van cortados a medida y amarrados.
3. **El buzzer no sonaba con el 2N2222:** se conectó directo a D25.
4. **Las pruebas corrían en la placa equivocada:** Thonny estaba en la Freenove (`SPIRAM`) y no en la ESP32 (COM8).
5. **El primer lector RFID nunca respondió** (ver la sección anterior). Se resolvió con un módulo nuevo, conectado directo y en el bus SPI por hardware.
6. **Conflicto de pines:** el RFID necesita 18, 19 y 23 (SPI). El reed pasó a GPIO15 y el azul del LED a GPIO2.
7. **El primer concepto (trabar la bici con el servo) no se cumplía:** un servo SG90 no tiene fuerza para eso. Se cambió el enfoque a **vigilancia y alarma**, y el servo pasó a ser el **obturador de privacidad** de la cámara.
8. **`Wifi Internal State Error`:** se arregló con `disconnect()` y apagar/prender el WiFi antes de conectar, más 3 reintentos.
9. **Broker público = cualquiera puede publicar y ver.** Solución: órdenes firmadas con HMAC-SHA256 y contador anti-repetición, y **fotos cifradas** con AES-256.
10. **OpenCV 5 ya no lee Caffe:** por eso MobileNet-SSD no corría y elegimos YOLOv5 en ONNX.
11. **YuNet solo veía caras:** se cambió a detección de **personas** (YOLOv5, COCO), que también detecta cuerpos y manos.
12. **El broker cortaba a la cámara por inactividad** y se perdía la siguiente foto. Solución: ping cada 30 s y reintento con reconexión.
13. **La powerbank tiene una sola salida:** cable USB "Y" para alimentar las dos placas.

### Cómo lo probamos

Antes de cargarlo a las placas, el firmware se probó en una **simulación** con módulos `machine`, `network`, `umqtt`, `mfrc522` y `cryptolib` de mentira y un reloj virtual: **65 pruebas** de la ESP32 (RFID del dueño y ajenas, tapa, obturador, firma, alarma de 2 niveles) y **20** de la Freenove (bot, cifrado de fotos). Después hubo una prueba **de punta a punta** con un broker MQTT real: ESP32 simulada ↔ UART ↔ Freenove simulada → broker (foto cifrada) → servidor que la descifra y la pasa por YOLO → resultado firmado → la ESP32 decide → Telegram. Fueron **19 pruebas**, incluidos los comandos del dashboard, la firma, la repetición y la caducidad. Detalle en [pruebas_pc/LEEME.md](pruebas_pc/LEEME.md).

---

## 🗓️ Avance por sprint

| Sprint | Entregable | Estado |
|--------|-----------|--------|
| 1 · HAL + MQTT | 3 sensores (MPU6050, HC-SR04, RFID) y 3 actuadores (servo, buzzer, LEDs de estado), tópicos, Tabla HAL | ✅ Código y pruebas · ✅ RFID (`0xB2`, lee tarjeta y llavero) y reed probados en la protoboard (30/nov) |
| 2 · CAM + IA | Cámara publica frames cifrados, IA de personas, la ESP32 decide | ✅ YOLOv5 probado con fotos reales |
| 3 · Firebase + carcasa | Firestore en las 2 direcciones, dashboard con control, carcasa | ✅ Firebase y dashboard · ✅ carcasa impresa · 🟡 montaje fijo y obturador · ⏭️ soldadura (siguiente paso) |
| 4 · Final | Video, reporte PDF, fotos de la versión final | ✅ Video en YouTube, reporte final en `docs/` y fotos del prototipo final |

---

## 🎨 Identidad visual

El logotipo es el mismo del dashboard: una **rueda con un escudo** al centro, en la paleta del panel (`#2F4A6D` acento · `#1E293B` tinta · `#E2E8F0` claro). Todos los archivos están en [`media/logos/`](media/logos/), en SVG (vectorial, con el texto convertido a trazos) y PNG.

| Marca | Logo (fondo claro) | Logo (fondo oscuro) |
|:---:|:---:|:---:|
| <img src="media/logos/bikesafe-marca.svg" width="72" alt="Marca BikeSafe"> | <img src="media/logos/bikesafe-logo.svg" height="56" alt="Logo BikeSafe"> | <img src="media/logos/muestra-logo-oscuro.png" height="84" alt="Logo BikeSafe para fondo oscuro"> |
| `bikesafe-marca.svg` · `bikesafe-marca-512.png` | `bikesafe-logo.svg` · `.png` | `bikesafe-logo-oscuro.svg` · `.png` |

Tipografía del logo: **Inter Display SemiBold** (SIL Open Font License).

---

## 🙏 Créditos y agradecimientos

- **Mtra. Ma. Verónica Tapia Ibarra**, por las revisiones del proyecto y el préstamo de sensores, actuadores y del lector RFID.
- **Gael**, por imprimir en 3D la carcasa de BikeSafe.
- Modelo de detección **YOLOv5s** de [Ultralytics](https://github.com/ultralytics/yolov5) (licencia AGPL-3.0), entrenado en COCO.

---

*Sistemas Programables · ISC TecNM León · ago-dic-2026*
