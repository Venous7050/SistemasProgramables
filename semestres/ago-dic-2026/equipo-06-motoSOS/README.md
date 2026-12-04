# MOTO SOS — Casco de rescate inmediato

![Estado: entrega académica](https://img.shields.io/badge/Estado-Entrega_acad%C3%A9mica-2563eb?style=flat-square)
![Semestre: ago-dic-2026](https://img.shields.io/badge/Semestre-ago--dic--2026-475569?style=flat-square)
![Materia: Sistemas Programables](https://img.shields.io/badge/Materia-Sistemas_Programables-0f766e?style=flat-square)

Casco inteligente de detección y respuesta ante emergencias. Proyecto de Sistemas Programables del Instituto Tecnológico de León. El ESP32 evalúa un impacto experimental, activa una prealerta local y permite cancelarla durante cinco segundos. Los servicios Python integran MQTT, Firebase Realtime Database, imágenes de cámara IP y Telegram. YOLO y OCR proporcionan contexto visual; no deciden directamente la activación de actuadores.

<details>
<summary><strong>Contenido</strong></summary>

- [Integrantes](#integrantes)
- [Arquitectura y estructura](#arquitectura-y-estructura)
- [Hardware y costos](#hardware-y-costos)
- [Inteligencia artificial y decisión de emergencia](#inteligencia-artificial-y-decisión-de-emergencia)
- [Requisitos](#requisitos)
- [Instalación](#instalación)
- [Configuración real](#configuración-real)
- [Ejecución](#ejecución)
- [Verificaciones esenciales](#verificaciones-esenciales)
- [Encabezados y configuraciones sin comentarios](#encabezados-y-configuraciones-sin-comentarios)
- [Seguridad y límites](#seguridad-y-límites)
- [Video y repositorio](#video-y-repositorio)
- [Validación final del proyecto](#validación-final-del-proyecto)

</details>

---

## Integrantes

| Nombre | Matrícula | Rol | Usuario de GitHub |
|---|---|---|---|
| Alan Mauricio Martínez Coronado | 23240005 | web, dashboard, MQTT, Firebase e integración de datos. | alanmcoronado7-wq |
| Emmanuel Alejandro García Silva | 23240007 | circuito, diseño físico y diagnóstico de conexiones GPS. | No documentado |
| Cristobal Guerrero Fernandez | 23240014 | montaje, soldadura, distribución y cableado. | No documentado |

Los tres participaron en firmware, ajustes y pruebas.

---

## Arquitectura y estructura

```text
docs/                      Documentación y reporte final
firmware/                  MicroPython, sensores, GPS, actuadores y lógica local
hardware/                  Diagramas de arquitectura y conexiones
interfaz/
  src/                     React, TypeScript y dashboard
  server/                  Gateway local y procesamiento de cámara
  functions/               Backend Firebase Functions
  scripts/                 Desarrollo, compilación y comprobaciones
  tests/                   Pruebas de interfaz, gateway y emuladores
  public/                  Recursos estáticos
media/                     Imágenes del proyecto
servidor/
  servidor/                Paquete Python; MQTT, Firebase, Telegram e IA
  tests/                   Pruebas aisladas existentes
  firebase/                Esquema y reglas de referencia del Bridge
  docs/                    Documentación técnica conservada
  requirements.txt         Entrada de instalación de dependencias
  .env.example             Plantilla del servidor
```

Sensores → ESP32 → MQTT → servicios Python → Firebase → dashboard.
Firebase recibe solicitudes autorizadas de la Web → servidor.firebase_commands → MQTT → ESP32 → acuse de GPIO.
Teléfono por HTTP → gateway/Python → YOLO/OCR → evidencia y Telegram.
El paquete interno `servidor` conserva su nombre para no romper imports; `servidor` es la carpeta principal. Reglas RTDB completas: [interfaz/database.rules.json](interfaz/database.rules.json). Tabla HAL: [docs/tabla_hal.md](docs/tabla_hal.md).

---

## Hardware y costos

Inventario basado en el [reporte final, tabla 1, páginas 5–6](docs/MotoSOS_Reporte_Final_2026.pdf#page=5) y la [tabla HAL](docs/tabla_hal.md). Los importes se expresarán en MXN. **ND = no documentado**: las fuentes disponibles no especifican cantidades de compra ni precios originales; ND no significa cero.

| Componente | Cantidad | Costo unitario (MXN) | Subtotal (MXN) |
|---|---:|---:|---:|
| ESP32 | 1 | $185 | $185 |
| Conexión USB | ND | ND | ND |
| MPU6050 | 1 | $85 | $85 |
| MAX30102 | 1 | $145 | $145 |
| DHT11 | 1 | $45 | $45 |
| GPS NEO-6M | 1 | $150 | $150 |
| Buzzer | 1 | $20 | $20 |
| Motor vibrador | 1 | $35 | $35 |
| Mini ventilador | 1 | $50 | $50 |
| Botón de cancelación | 1 | $10 | $10 |
| Casco | ND | ND | ND |
| Materiales de montaje y cableado | 1 | $100 | $100 |
| Teléfono con cámara IP | ND | ND | ND |
| Computadora | ND | ND | ND |
| **Costo total estimado (MXN)** | — | — | **$825.00** |

Pendiente: documentar la cantidad y el costo unitario original de cada renglón; desglosar los materiales de montaje y cableado, y precisar si el teléfono, la computadora y otros equipos reutilizados forman parte del presupuesto. Sin esos datos no se pueden verificar cantidades ni operaciones monetarias. Cada subtotal será cantidad × costo unitario y el total será la suma de subtotales; no se asignaron precios estimados.

---

## Inteligencia artificial y decisión de emergencia

**IA visual del servidor.** Se implementa YOLO de Ultralytics con **YOLOv8n (`yolov8n.pt`) como modelo predeterminado**, sustituible mediante `YOLO_MODEL_PATH`, y **EasyOCR** en español e inglés. Utiliza imágenes de la cámara IP del teléfono: YOLO localiza objetos y personas y cuenta automóviles, motocicletas, autobuses y camiones. EasyOCR busca matrículas candidatas en la escena y recortes de vehículos, con ampliación, mejora de contraste y filtros de formato alfanumérico. Las candidatas permanecen sin verificar y no atribuyen participación en un accidente.

Los valores predeterminados verificados en el código son: confianza YOLO **0.35** para fotografías (`vision_ia.py`) y **0.50** para el flujo en vivo (`camera_worker.py`), ambos ajustables con `YOLO_CONF`; IoU **0.45** para la supresión de cajas solapadas (`YOLO_IOU`); confianza OCR mínima **0.23** (`OCR_CONF`) y formato válido de 5–9 caracteres con letras y números. OCR se ejecuta si hay vehículos detectados o se configura `PLATE_MODEL_PATH`; este detector especializado opcional usa confianza **0.25**, pero no se acreditan pesos especializados activos en la documentación. Estos umbrales filtran detecciones y texto; no son probabilidades de accidente.

**Reglas del firmware.** La emergencia se decide mediante una máquina de estados, no mediante YOLO. El MPU6050 aporta `ax`, `ay` y `az`: se calcula `sqrt(ax² + ay² + az²)` en G, incluida la gravedad. Con el sistema armado, sin bloqueo manual ni inmunidad, una magnitud **> 1.5 G** inicia la prealerta sonora y háptica. Se puede cancelar con botón o solicitud remota durante **5000 ms**; al vencer la ventana sin cancelación se publica la emergencia confirmada por MQTT. El rearme requiere una lectura **< 1.2 G** y respetar la inmunidad de **3000 ms** tras cancelar o **15000 ms** tras confirmar. Son reglas experimentales; no diagnostican un accidente. El notificador intenta enviar el aviso de texto antes de capturar y analizar la foto: la IA aporta contexto y no determina la confirmación ni la activación local de actuadores.

Valores contrastados directamente con `firmware/config.py`, `firmware/sensores.py`, `firmware/emergencias.py`, `firmware/app.py`, `servidor/servidor/configuracion.py`, `servidor/servidor/ia/vision_ia.py`, `servidor/servidor/camera_worker.py` y `servidor/servidor/emergency_notifier.py`. Detalle en el [reporte final: procesamiento visual, p. 8](docs/MotoSOS_Reporte_Final_2026.pdf#page=8), [implementación de cámara e IA, pp. 23–24](docs/MotoSOS_Reporte_Final_2026.pdf#page=23), la [tabla HAL y umbral de impacto](docs/tabla_hal.md) y el [esquema de datos de eventos e IA](docs/esquema.md). Los umbrales anteriores son los predeterminados del código; no se consultaron configuraciones privadas para afirmar valores activos.

---

## Requisitos

- Windows 10/11 para los BAT y el coordinador de procesos integrado.
- Python y las dependencias fijadas en `servidor/servidor/requirements.txt`. El entorno original usa Python 3.14.7; compatibilidad con otras versiones no comprobada en esta preparación.
- Node.js >=24.12 para Vite/interfaz y npm. Functions declara Node 22 para su entorno de ejecución Firebase; respeta esa versión al desplegarlo.
- ESP32 con MicroPython, MQTT compatible y red Wi-Fi de 2.4 GHz.
- Proyecto Firebase con Realtime Database y Authentication; cuenta de servicio privada para el servidor. Storage es opcional según disponibilidad.
- Teléfono con cámara IP que ofrezca `/shot.jpg` y `/video`; bot y chat de Telegram para los avisos.
- Modelo YOLOv8n obtenido de Ultralytics y guardado localmente; los pesos y dependencias instaladas se excluyen del repositorio.

---

## Instalación

Desde PowerShell, en la raíz del repositorio:

```powershell
cd servidor
py -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
Copy-Item .env.example .env
New-Item -ItemType Directory -Force secrets
cd ..\interfaz
npm ci
Copy-Item .env.example .env.local
# Solo si se trabajará con Functions o sus emuladores:
npm ci --prefix functions
cd ..
```

Las bibliotecas de IA requieren espacio y ruedas compatibles de PyTorch/OpenCV. No se sustituyeron versiones ni se reinstalaron paquetes durante esta preparación. Completa los ejemplos localmente; no publiques los archivos resultantes.

---

## Configuración real

### Firmware y HAL

Copia `firmware/config_local.example.py` como `config_local.py` en la placa y completa `WIFI_SSID` y `WIFI_PASSWORD`. Copia los archivos `.py` de `firmware/` a la raíz del ESP32, incluido `main.py`. `firmware/config.py` concentra configuración y tópicos: SDA21/SCL22, DHT11 GPIO15, buzzer GPIO18, ventilador GPIO19, vibrador GPIO13, botón GPIO4 activo bajo y GPS UART2 TX26/RX27 a 9600 baudios. TX del GPS va a RX GPIO27 del ESP32.

### servidor/.env

- MQTT: `MQTT_BROKER`, `MQTT_PORT`, `MQTT_KEEPALIVE`; hacer coincidir con `firmware/config.py`. La configuración de demostración usa `broker.hivemq.com:1883` sin TLS. Los tópicos `motosos/...` se conservan.
- Firebase: `FIREBASE_DATABASE_URL`, `FIREBASE_CREDENTIALS=secrets/serviceAccountKey.json` y `FIREBASE_STORAGE_BUCKET` si procede. Coloca la cuenta de servicio en `servidor/secrets/`; no se incluye. Configura permisos y usuarios en tu proyecto antes de operar.
- Telegram: `TELEGRAM_TOKEN` y `TELEGRAM_CHAT_ID`. El notificador usa `sendMessage` y `sendPhoto`; requiere Internet y destinatario configurado.
- Cámara: `CAMERA_BASE_URL` con el origen HTTP del teléfono, sin usuario, contraseña ni ruta. Se derivan `/shot.jpg` y `/video`. Usa `CAMERA_ROTATION` y las variables `MOTOSOS_CAMERA_*` del ejemplo según el montaje y los hosts/puertos permitidos.
- IA: guarda `yolov8n.pt` en `servidor/` o define `YOLO_MODEL_PATH` con una ruta local. El modelo no está incluido. `PLATE_MODEL_PATH` es opcional; OCR produce candidatas no verificadas.
- Integración: `MOTOSOS_GATEWAY_PORT=8765`, `MOTOSOS_WEB_PORT=5173` por defecto. La interfaz se localiza automáticamente en `../interfaz`; si usas otra ubicación establece `MOTOSOS_WEB_PATH`. Los servicios web resuelven `../servidor`, con override `MOTOSOS_BRIDGE_PATH`.

### interfaz/.env.local

Completa `VITE_FIREBASE_*` con la configuración pública de tu misma aplicación Firebase; establece `VITE_USE_EMULATORS` y `VITE_DATA_MODE` según el entorno. Conserva `VITE_CAMERA_GATEWAY_URL=same-origin` y `VITE_ADMIN_API_URL` vacío como en el ejemplo, para utilizar la integración local prevista. El gateway procesa credenciales únicamente en servidor. El usuario cliente necesita los permisos existentes para consultar vistas y crear solicitudes propias de comando.

`.env.lan.example` conserva la alternativa LAN/HTTPS. Si se usa, completa las rutas de certificado y clave privados fuera del control de versiones. No se desplegaron reglas, Functions ni Hosting en esta preparación.

---

## Ejecución

Con configuración y dependencias listas, desde la raíz en Windows:

```powershell
.\servidor\INICIAR_MOTOSOS_BRIDGE.bat
.\interfaz\INICIAR_MOTOSOS_WEB.bat
```

Los BAT invocan el coordinador `servidor.arranque`, administran identidad de procesos y evitan duplicados. El gateway y el visor se abren bajo los puertos configurados; el coordinador Web abre `/dashboard`. Para detener solo los procesos del proyecto:

```powershell
.\interfaz\DETENER_MOTOSOS_WEB.bat
.\servidor\DETENER_MOTOSOS_BRIDGE.bat
```

Para ejecutar servicios Python individualmente, abre terminales independientes en `servidor/`, activa su `.venv` y utiliza:

```powershell
python -m servidor.mqtt_bridge
python -m servidor.firebase_commands
python -m servidor.emergency_notifier
```

Para la interfaz sin el coordinador: `cd interfaz` y `npm run dev`; el proxy requiere el gateway correspondiente. `npm run dev:local` delega el arranque completo al coordinador Windows. Evita combinar arranque manual y coordinado sobre los mismos puertos. La compilación es `npm run build`; `npm run preview` sirve la compilación local.

---

## Verificaciones esenciales

```powershell
cd servidor
.\.venv\Scripts\python.exe -m unittest discover -s tests -p test_gps_emergencia.py
.\.venv\Scripts\python.exe -m unittest discover -s tests -p test_comunicaciones.py
.\.venv\Scripts\python.exe -m unittest discover -s tests -p test_startup.py
cd ..\interfaz
npm run build
npm run functions:build
npm test -- tests/device-command-service.test.ts tests/command-ack.test.tsx tests/telemetry-live-state.test.tsx
```

Son verificaciones de código y mocks; no prueban el hardware ni envían avisos reales. Las pruebas de reglas requieren Java 21, Firebase Emulator Suite y los comandos existentes `npm run test:rules`/`npm run test:isolated`; no se ejecutan automáticamente al preparar la entrega. Los comandos de arranque y diagnóstico con acceso Firebase/cámara usan servicios reales y no forman parte de esta validación aislada.

---

## Encabezados y configuraciones sin comentarios

Los fuentes propios incluyen proyecto, materia, objetivo específico, integrantes y números de control con comentarios válidos para cada lenguaje. Los JSON no admiten esos encabezados: `package*.json` fija scripts/dependencias; `tsconfig*.json` controla TypeScript; `firebase*.json` y `.firebaserc` resuelven emuladores/Hosting/Functions; `database.rules.json` define reglas RTDB; `manifest*.json` define PWA. Sus objetivos se documentan aquí y su sintaxis se conserva. Los lockfiles y recursos binarios no se alteran con comentarios.

---

## Seguridad y límites

Se excluyen `.env` privados, `config_local.py`, cuentas de servicio, claves, evidencias privadas, modelos, cachés, entornos y dependencias instaladas. Se conservan plantillas sin secretos. El broker público sin TLS sigue siendo una limitación heredada; los umbrales y mediciones son experimentales y el sistema no es un dispositivo médico certificado.

La documentación anterior registra exposición de credenciales durante el desarrollo. Excluirlas de esta versión no las elimina del historial: confirmar la rotación de Wi-Fi, Telegram y cualquier clave comprometida antes de publicar. No se reescribió historial ni se consultó producción. La rama `entrega-final-motosos` conserva el historial Bridge; las ramas `historial-web/*` preservan separadamente el historial Web. No se fusionaron automáticamente historiales no relacionados ni se hizo push.

---

## Video y repositorio

- [Video demostrativo](https://www.youtube.com/watch?v=hwcKtMKxxhQ)
- [Repositorio existente](https://github.com/alanmcoronado7-wq/SistemasProgramables)

El equipo confirma terminado el video y el montaje final sin protoboard. Reporte Word/PDF concluido en fase 1, sin regenerarlo en estas fases.

---

## Validación final del proyecto

Durante el cierre de MotoSOS realizamos 52 pruebas automatizadas de Python y 5 pruebas de la aplicación web, obteniendo resultados satisfactorios.

Estas pruebas nos permitieron comprobar distintos aspectos del software después de organizar el repositorio en las carpetas firmware, servidor e interfaz.

Como equipo, reconocemos que las pruebas automatizadas no sustituyen las comprobaciones físicas del casco y que todavía existen oportunidades de mejora para futuras versiones.
