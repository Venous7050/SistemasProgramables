# SIPME — Sistema Inteligente de Préstamo de Material Electrónico

![Estado](https://img.shields.io/badge/estado-completado-brightgreen)
![Semestre](https://img.shields.io/badge/semestre-ago--dic--2026-blue)
![Materia](https://img.shields.io/badge/materia-Sistemas%20Programables-orange)

> **Semestre:** ago-dic-2026  
> **Materia:** Sistemas Programables — ISC TecNM León  
> **Integrantes:**

| Nombre | Matrícula | Rol | GitHub |
|--------|-----------|-----|--------|
| Christian de Jesús Ramírez Ramos | 23240405 | Backend .NET, IA, Web, Móvil y Firmware Core | [@CryZRz](https://github.com/CryZRz) |
| Diego Sánchez Arista | 23241079 | Hardware, HAL de Actuadores y Pruebas MQTT | pendiente |
| Mauricio Fernando Salcedo Olivares | 23241151 | Electrónica Física, Ensamble de Carcasa y Validación | pendiente |

---

## Descripción General

**SIPME** busca facilitar y automatizar la administración de los préstamos y devoluciones de material y componentes electrónicos, ayudando a la maestra a llevar un control preciso, ordenado y en tiempo real sobre qué alumno tiene cada recurso, agilizando la entrega y recepción en sitio y reduciendo extravíos, préstamos duplicados o errores de registro manual.

---

## Requerimientos

| Área | Herramienta / Tecnología | Propósito en el Sistema |
|------|--------------------------|-------------------------|
| Backend API | .NET SDK y C# | Servidor REST, autenticación y control de préstamos |
| Base de datos | PostgreSQL con `pgvector` | Almacenamiento relacional y vectores faciales |
| Broker MQTT | Mosquitto | Mensajería entre los nodos ESP32 |
| Cliente Web | Node.js, npm, TypeScript y Angular | Interfaz web administrativa |
| Cliente Móvil | JDK, Android SDK, Gradle y Kotlin | Aplicación móvil Android |
| Firmware Embebido | MicroPython y `mpremote` | Programación y carga de código en ESP32 y ESP32-CAM |

---

## Arquitectura del Sistema

![Arquitectura del sistema SIPME](hardware/diagrama_arquitectura_general.png)

### Arquitectura del Backend .NET

El servidor en `ElectronicLoanSystemBackend/ElectronicLoanSystem` sigue una arquitectura en capas con inyección de dependencias:

- **Controllers:** exponen la API REST protegida con JWT Bearer y roles `Admin` y `Student`, además de manejo centralizado de errores en `ApiExceptionHandler`.
- **Services:** implementan reglas de negocio, validación de NIP con `PinHash`, inferencia facial con `FaceAiSharp` sobre `OnnxRuntime` y decodificación QR con `ZXing.Net`.
- **Mapping:** mapeo estático entre entidades y DTOs mediante `Riok.Mapperly`.
- **Data:** `AppDbContext` sobre `IdentityDbContext` con Entity Framework Core, `Npgsql` y `Pgvector.EntityFrameworkCore`.

```mermaid
flowchart LR
    C["Controllers REST\nAuth, Student, Group,\nMaterial, Bucket, Loan, EspActions"] --> S["Services\nLógica de negocio,\nPinHash, FaceAiSharp, ZXing.Net"]
    S --> M["Mapping\nRiok.Mapperly"]
    S --> D["Data — AppDbContext\nEF Core + Npgsql + Identity"]
    D --> P["PostgreSQL 17 + pgvector\nTabla relacional + vector 512d"]
```

| Controlador | Ruta Base | Endpoints Principales |
|-------------|-----------|-----------------------|
| `AuthController` | `/api/auth` | `POST login`, `POST login/esp`, `POST login/face`, `POST login/face/esp`, `GET/POST/DELETE embedding`, `GET verify` |
| `StudentController` | `/api/students` | CRUD paginado de alumnos, grupo y hash de NIP |
| `GroupController` | `/api/group` | CRUD paginado de grupos y periodos académicos |
| `MaterialController` | `/api/material` | CRUD de materiales con `MaterialUid` para QR y filtro `withoutBucket` |
| `BucketController` | `/api/bucket` | CRUD de cajones, conteo en `/count` y asignación de materiales |
| `LoanController` | `/api/loans` | Consulta por rol y estado, creación de préstamo y devolución en `POST /{loanId}` |
| `EspActionsController` | `/api/esp/actions` | Lectura de códigos QR desde imagen multipart o buffer raw Gray8 |

### Tópicos MQTT

Broker MQTT en puerto TCP `1883` desacoplando **ESP32 Cliente 1** `esp-main`, **ESP32 Cliente 2** `esp-buckets` y **ESP32 Cliente 3** `esp-cam`:

| Tópico | Dirección | Payload | Descripción |
|--------|-----------|---------|-------------|
| `/buckets` | `esp-main` → `esp-buckets` | `/1/open`, `/1/close` ... `/4/open`, `/4/close` | Abre o cierra el compartimento N accionando su servomotor |
| `/auth/faceid` | `esp-main` → `esp-cam` | `/login` o `/cancel` | Activa o cancela la captura facial continua en ESP32-CAM |
| `/auth/faceid/response` | `esp-cam` → `esp-main` | `{"token":"...","user":{...},"role":"..."}` | Devuelve el JWT y perfil del estudiante autenticado por FaceID |
| `/loans/qr` | `esp-main` → `esp-cam` | `{"action":"scan","materialUid":"..."}` o `/cancel` | Solicita validar que el código QR coincida con el material pedido |
| `/loans/qr/response` | `esp-cam` → `esp-main` | `{"ok":true,"materialUid":"..."}` | Confirma la lectura del QR para registrar el préstamo y cerrar cajón |

---

## Hardware

| # | Imagen | Componente | Tipo | Cantidad | Costo aprox. MXN |
|---|--------|------------|------|----------|------------------|
| 1 | ![ESP32 DevKit V1](hardware/componentes/esp32_devkit_v1.png) | ESP32 DevKit V1 — ESP-WROOM-32 | Microcontrolador | 2 | $280 MXN — $140 c/u |
| 2 | ![Freenove ESP32-WROVER CAM](hardware/componentes/esp32_cam.png) | Freenove ESP32-WROVER CAM OV2640 + PSRAM | Cámara | 1 | $190 MXN |
| 3 | ![Pantalla TFT ST7735](hardware/componentes/pantalla_st7735.png) | Pantalla TFT LCD ST7735 160x128 px | Display SPI | 1 | $130 MXN |
| 4 | ![Teclado Matricial 4x4](hardware/componentes/teclado_matricial_4x4.png) | Teclado Matricial 4x4 | Matriz digital | 1 | $35 MXN |
| 5 | ![Lector NFC PN532](hardware/componentes/lector_nfc_pn532.png) | Lector NFC/RFID PN532 13.56 MHz | Lector I2C | 1 | $150 MXN |
| 6 | ![Módulo Buzzer](hardware/componentes/modulo_buzzer.png) | Zumbador Piezoeléctrico — Buzzer | Actuador sonoro | 1 | $25 MXN |
| 7 | ![Servomotor 360](hardware/componentes/servomotor_360.png) | Servomotores de Rotación Continua 360° | Actuadores PWM | 4 | $440 MXN — $110 c/u |
| 8 | ![Sensor DHT11](hardware/componentes/sensor_dht11.png) | Sensor DHT11 | Sensor ambiental | 1 | $45 MXN |
| 9 | ![Módulo GPS NEO-6M](hardware/componentes/modulo_gps_neo6m.png) | Módulo GPS NEO-6M NMEA | Sensor UART | 1 | $160 MXN |
| **Total** | | | | | **$1,455 MXN** |

### Diagrama de conexiones y Mapeo de Puertos GPIO

![Diagrama de conexiones ESP32 Cliente 1](hardware/diagrama_esp32_cliente1.png)

![Diagrama de conexiones ESP32 Cliente 2 y Cliente 3](hardware/diagrama_esp32_cliente2_cliente3.png)

| Nodo ESP32 | GPIO | Periférico | Señal / Bus | Archivo HAL |
|------------|------|------------|-------------|-------------|
| Cliente 1 — Terminal | GPIO 2, 4, 5 | TFT ST7735 | DC, RESET, CS / Control SPI | `display_manager.py`, `ST7735.py` |
| Cliente 1 — Terminal | GPIO 18, 23 | TFT ST7735 | SCK, MOSI / SPI 2 VSPI 20 MHz | `spi_manager.py` |
| Cliente 1 — Terminal | GPIO 26, 25, 33, 32 | Teclado 4x4 | Filas R1 a R4 / Pin.IN PULL_UP | `keypad_manager.py` |
| Cliente 1 — Terminal | GPIO 13, 12, 14, 27 | Teclado 4x4 | Columnas C1 a C4 / Pin.OUT | `keypad_manager.py` |
| Cliente 1 — Terminal | GPIO 22, 21 | NFC PN532 | SCL, SDA / SoftI2C 400 kHz 0x24 | `i2c_manager.py`, `nfc_manager.py` |
| Cliente 1 — Terminal | GPIO 19 | Buzzer | Señal digital y PWM | `buzzer_manager.py` |
| Cliente 2 — Actuador | GPIO 12, 13, 27, 26 | Servos 1 a 4 | PWM 50 Hz, 1.0 a 2.0 ms | `servo_manager.py` |
| Cliente 2 — Actuador | GPIO 4 | Sensor DHT11 | Digital 1-Wire `dht.DHT11` | `humidity_manager.py` |
| Cliente 2 — Actuador | GPIO 17, 16 | GPS NEO-6M | UART2 TX / RX a 9600 bps | `gps_manager.py`, `micropyGPS.py` |
| Cliente 3 — Cámara | GPIO 4, 5, 18, 19, 36, 39, 34, 35 | OV2640 D0–D7 | Bus paralelo 8 bits QVGA Grayscale | `camera_manager.py` |
| Cliente 3 — Cámara | GPIO 21, 22, 26, 27, 25, 23 | OV2640 Control | XCLK, PCLK, SIOD, SIOC, VSYNC, HREF | `camera_manager.py` |

---

## Software y Firmware

### Cómo ejecutar el sistema completo

**1. Levantar el broker MQTT:**
```bash
mosquitto
```

**2. Ejecutar el Backend en .NET:**
```bash
cd ElectronicLoanSystemBackend/ElectronicLoanSystem
dotnet ef database update
dotnet run --urls http://localhost:8000
```

**3. Ejecutar el Cliente Web en Angular 22:**
```bash
cd ElectronicLoanSystemWebClient
npm install
npm start
```

**4. Cargar firmware en los tres nodos ESP32:**
Configura credenciales Wi-Fi, `mqtt_broker` y `api_base_uri` en `src/constants.py` y `src/app.py` de cada cliente y carga los archivos con `mpremote`:
```bash
cd ElectronicLoanSystemEsp32Client1/src && mpremote cp * :
cd ElectronicLoanSystemEsp32Client2/src && mpremote cp * :
cd ElectronicLoanSystemEsp32Client3/src && mpremote cp * :
```

**5. Compilar el Cliente Android:**
```bash
cd ElectronicLoanSystemAndroidClient
./gradlew :app:assembleDebug -PapiBaseUrl=http://TU_IP_LOCAL:8000/
```

### Librerías ESP32 — MicroPython

| Librería | Uso |
|----------|-----|
| `umqtt.simple` / `mqtt_lib.py` | Cliente MQTT en los tres nodos ESP32 |
| `uasyncio` | Concurrencia cooperativa entre NFC, teclado, pantalla y MQTT en Cliente 1 |
| `machine` / `network` | Control de pines GPIO, SPI, SoftI2C, UART, PWM y Wi-Fi |
| `dht` | Lectura de humedad y temperatura en Cliente 2 |
| `camera` | Captura QVGA GRAYSCALE con PSRAM en Cliente 3 |
| `ST7735` / `pn532` / `micropyGPS` | Drivers de pantalla TFT, lector NFC y parser NMEA |

### Librerías del Backend, Web y Android

| Componente | Librerías Principales | Uso |
|------------|-----------------------|-----|
| Backend .NET | `EntityFrameworkCore`, `Npgsql`, `Pgvector.EntityFrameworkCore`, `JwtBearer`, `Riok.Mapperly` | API REST, persistencia relacional y vectorial, autenticación JWT |
| Backend IA y QR | `FaceAiSharp.Bundle`, `Microsoft.ML.OnnxRuntime`, `ZXing.Net`, `SixLabors.ImageSharp` | Detección facial, *embeddings* 512d y decodificación QR |
| Cliente Web | `Angular 22`, `Tailwind CSS 4`, `DaisyUI 5`, `@lucide/angular`, `angularx-qrcode` | Panel administrativo, gestión de inventario y generación de QR |
| Cliente Android | `Kotlin`, `Jetpack Compose`, `Material 3`, `Retrofit 3`, `CameraX`, `Android Keystore`, `HostApduService` | App móvil para alumno y admin, emulación NFC HCE y registro FaceID |

---

## Inteligencia Artificial

- **Modelo:** `FaceAiSharp.Bundle` sobre `Microsoft.ML.OnnxRuntime` en el backend .NET, más `ZXing.Net` para lectura de códigos QR.
- **Qué detecta:** Rostros y puntos de referencia faciales en imágenes QVGA 320x240 en escala de grises enviadas por la ESP32-CAM o capturas de registro desde la app Android; además de códigos QR de materiales al abrir cada compartimento.
- **Cómo toma decisiones:** Alinea el rostro, genera un vector *embedding* de **512 dimensiones** y ejecuta búsqueda por similitud en PostgreSQL + `pgvector` usando `CosineDistance`; si supera el umbral emite el token JWT y `esp-cam` lo publica en `/auth/faceid/response`. En préstamos, `esp-cam` valida que el QR leído coincida con el `MaterialUid` esperado antes de confirmar el préstamo y cerrar el cajón.
- **Confianza mínima aceptada:** **45 por ciento** de similitud, equivalente a una distancia coseno máxima de **0.55**.

---

## Demostración

**Video demostrativo en YouTube:** [Ver video](https://youtu.be/orypRO6KMBs)

### Fotos del prototipo final

| Gabinete modular 2x2 | Vistas del prototipo final |
|----------------------|----------------------------|
| ![Gabinete modular](media/prototipo/prototipo_gabinete.jpeg) | ![Vistas del prototipo](media/prototipo/prototipo_vistas.jpeg) |

### Pantallas generales — Aplicación Web

| Inicio de sesión | Panel Administrador | Panel Estudiante |
|------------------|---------------------|------------------|
| ![Login Web](media/web/01_login.png) | ![Panel Admin](media/web/02_panel_admin.png) | ![Panel Estudiante](media/web/12_panel_estudiante.png) |

| Estudiantes | Grupos | Materiales |
|-------------|--------|------------|
| ![Estudiantes](media/web/03_estudiantes.png) | ![Grupos](media/web/05_grupos.png) | ![Materiales](media/web/06_materiales.png) |

| Cajones | Préstamos |
|---------|-----------|
| ![Cajones](media/web/08_cajones.png) | ![Préstamos](media/web/10_prestamos.png) |

### Pantallas principales — Aplicación Móvil Android

| Inicio de sesión | Panel Estudiante | Préstamos | Acceso ESP32 NFC HCE |
|------------------|------------------|-----------|----------------------|
| ![Login Android](media/movil/01_movil_login.jpg) | ![Panel Android](media/movil/02_movil_panel.jpg) | ![Préstamos Android](media/movil/03_movil_prestamos.jpg) | ![NFC HCE Android](media/movil/04_movil_nfc_hce.jpg) |

---

## HAL — Hardware Abstraction Layer

| # | Componente | Pin ESP32 | Tópico MQTT / Bus | Unidad | Rango válido |
|---|-----------|-----------|-------------------|--------|--------------|
| 1 | Pantalla TFT ST7735 | GPIO 2, 4, 5, 18, 23 | SPI 2 VSPI 20 MHz | Píxeles RGB565 | 160x128 px |
| 2 | Teclado Matricial 4x4 | GPIO 26, 25, 33, 32 / 13, 12, 14, 27 | Matriz digital | Tecla ASCII | 0–9, A–D, `*`, `#` |
| 3 | Lector NFC PN532 | GPIO 22 SCL, 21 SDA | SoftI2C 400 kHz, 0x24 | NDEF / APDU | `<no_control>\|<nip>` |
| 4 | Buzzer Piezoeléctrico | GPIO 19 | Digital OUT / PWM | Segundos / Hz | Pulso 0.5 s / PWM |
| 5 | Servomotores 360° x4 | GPIO 12, 13, 27, 26 | `/buckets` | PWM 50 Hz, ms | 1.0 a 2.0 ms por cajón 1–4 |
| 6 | Sensor DHT11 | GPIO 4 en Cliente 2 | Digital 1-Wire | % HR / °C | 20–90 % HR, 0–50 °C |
| 7 | Módulo GPS NEO-6M | GPIO 17 TX, 16 RX | UART2 9600 bps | Sentencias NMEA | Coordenadas UTC-6 |
| 8 | Cámara OV2640 | Bus paralelo + SCCB en Cliente 3 | `/auth/faceid*`, `/loans/qr*` | Raw Grayscale | 320x240 px, 76,800 bytes |

---

## Esquema de Base de Datos — PostgreSQL + pgvector

![Diagrama entidad-relación de la base de datos](hardware/diagrama_base_datos.png)

```mermaid
erDiagram
    AspNetRoles ||--o{ AspNetUserRoles : asigna
    AspNetUsers ||--o{ AspNetUserRoles : tiene
    AspNetUsers ||--o| Students : perfil
    Groups ||--o{ Students : agrupa
    Buckets ||--o{ Materials : contiene
    Materials ||--o{ Loans : registra
    AspNetUsers ||--o{ Loans : solicita

    AspNetUsers {
        string Id PK
        string UserName
        string Email
        string Name
        string LastName
        string PinHash
        vector_512 FaceEmbedding
    }
    Students {
        int Id PK
        string ControlNumber
        int Semester
        string UserId FK
        int GroupId FK
    }
    Groups {
        int Id PK
        string Name
        string Schedule
        string Period
    }
    Buckets {
        int Id PK
        int BucketNumber UK
        string Name
    }
    Materials {
        int Id PK
        string Name
        string MaterialUid
        int BucketId FK
    }
    Loans {
        int Id PK
        datetime StartDate
        datetime EndDate
        int MaterialId FK
        string UserId FK
    }
```

| Tabla PostgreSQL | Campos Clave | Relaciones y Restricciones |
|------------------|--------------|----------------------------|
| `AspNetUsers` | `Id`, `UserName`, `Email`, `Name`, `LastName`, `PinHash`, `FaceEmbedding` vector 512d | Extiende `IdentityUser`; relación 1:1 opcional con `Students`; roles `Admin` y `Student` |
| `Students` | `Id`, `ControlNumber`, `Semester`, `UserId`, `GroupId` | Pertenece a 1 `AspNetUsers` y a 1 `Groups` |
| `Groups` | `Id`, `Name`, `Schedule`, `Period` | Relación 1:N con `Students` |
| `Buckets` | `Id`, `BucketNumber`, `Name` | Índice único en `BucketNumber` 1 a 4; relación 1:N con `Materials` |
| `Materials` | `Id`, `Name`, `MaterialUid`, `BucketId` | Relación N:1 opcional con `Buckets` con `OnDelete SetNull`; `MaterialUid` en QR |
| `Loans` | `Id`, `StartDate`, `EndDate`, `MaterialId`, `UserId` | Préstamo activo cuando `EndDate` es nulo; impide doble préstamo simultáneo |

---

## Retos técnicos encontrados

1. **Limitación de memoria RAM en ESP32-CAM durante captura continua:** Enviar imágenes de alta resolución provocaba `MemoryError`. Se configuró el sensor OV2640 en `GRAYSCALE` QVGA 320x240 con `fb_location=camera.PSRAM`, reduciendo cada frame a 76,800 bytes crudos y liberando memoria con `gc.collect`.
2. **Coordinación asíncrona no bloqueante entre tres nodos ESP32:** Mantener responsivos el lector NFC PN532, el teclado 4x4 y la pantalla TFT mientras la ESP32-CAM procesa FaceID o QR requirió diseñar una máquina de estados con `uasyncio` desacoplada vía MQTT.
3. **Gestión de GPIO 12 como strapping pin en ESP32 Cliente 2:** Se calibró el control PWM de los servomotores 360° desinicializando la señal tras cada giro para evitar vibraciones, consumo en reposo e interferencias al arrancar.
4. **Compatibilidad multiprotocolo en lector NFC PN532:** Se unificó la lectura de tarjetas físicas MIFARE Classic, etiquetas NTAG/NDEF y emulación virtual HCE desde Android entregando el formato `<numero_control>|<nip>`.

---

*Sistemas Programables · ISC TecNM León · ago-dic-2026*
