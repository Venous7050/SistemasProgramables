# ARQUITECTURA INTEGRAL DEL ECOSISTEMA MOTOSOS

**Fecha de actualización:** 9 de noviembre de 2026  
**Componentes del Ecosistema:**
1. **Casco Inteligente (`../HAL/` en `MotoSOS_Bridge`):** Firmware MicroPython para ESP32 con sensores físicos (MPU6050, NTC, GPS NEO-6M, botón GPIO14) y actuadores GPIO (ventilador GPIO25, buzzer GPIO26, vibrador GPIO27).
2. **Puente de Servicios e Inteligencia Artificial (`servidor/` en `MotoSOS_Bridge`):** Proceso unificado en Python (`UnifiedRuntime`) que integra broker MQTT, Firebase Realtime Database, cámara IP Android/RTSP, visión artificial YOLOv8 + EasyOCR y alertas vía Telegram Bot API.
3. **Plataforma Web, Pasarela LAN HTTPS y Cloud Functions (`MotoSOS_Web`):** Aplicación progresiva (PWA) en React 19 + TypeScript + Three.js + Leaflet, respaldada por Firebase Cloud Functions v2 y una pasarela local HTTPS/MQTT de baja latencia.

---

## 1. Diagrama General de Arquitectura del Ecosistema MotoSOS

```mermaid
flowchart TD
    subgraph Casco_ESP32["Casco Inteligente (ESP32 MicroPython)"]
        SENS["Sensores Físicos (MPU6050, NTC, GPS NEO-6M, Botón GPIO14)"]
        FSM["Máquina de Estados de Emergencia (MaquinaEmergencia)"]
        ACT["Actuadores GPIO (Ventilador 25, Buzzer 26, Vibrador 27)"]
        MQTT_ESP["Cliente MQTT ESP32 (Cola Offline 25 eventos)"]
        SENS --> FSM
        FSM --> ACT
        FSM --> MQTT_ESP
        MQTT_ESP --> ACT
    end

    subgraph Broker_Red["Transporte IoT"]
        MOSQ["Broker MQTT (motosos/telemetria, emergencia, estado, comandos, actuadores/estado)"]
    end

    subgraph Bridge_Python["MotoSOS_Bridge (UnifiedRuntime Python)"]
        MBRIDGE["mqtt_bridge.py (Validación y Sincronización RTDB)"]
        ENOTIF["emergency_notifier.py (Orquestador de Incidentes)"]
        FCMD["firebase_commands.py (Despachador de Comandos)"]
        CAM["camara_ip.py (Captura Snapshot HTTP/MJPEG)"]
        YOLO["vision_ia.py (YOLOv8n + EasyOCR)"]
        LEVID["local_evidence.py + evidence_retention.py (Almacenamiento Local Privado)"]
        TG["telegram_service.py (Alertas + Foto + Google Maps)"]
    end

    subgraph Nube_Firebase["Infraestructura Firebase"]
        AUTH["Firebase Authentication (Custom Claims + Versión de Sesión)"]
        RTDB["Firebase Realtime Database (/dispositivos, /comandos, /historial_emergencias, /evidencias, /vistas)"]
        CF["Cloud Functions v2 (RBAC, Proyecciones /vistas, Auditoría, Retención)"]
    end

    subgraph Web_PWA["MotoSOS_Web (React 19 PWA + Servidor LAN HTTPS)"]
        LGW["Pasarela Local HTTPS (local-gateway-middleware.mjs + local-command-gateway.mjs)"]
        UI_DASH["Dashboard + Visor 3D Three.js + Gráficas Telemetría"]
        UI_MAP["Mapa GPS Leaflet + Historial de Incidentes"]
        UI_CAM["Visor Cámara IP + Evidencias IA"]
        UI_CTRL["Panel de Control Remoto + Administración RBAC"]
    end

    MQTT_ESP <-->|"TCP 1883 / TLS 8883"| MOSQ
    MOSQ -->|"motosos/telemetria, emergencia, actuadores/estado"| MBRIDGE
    MOSQ -->|"motosos/emergencia"| ENOTIF
    FCMD -->|"motosos/comandos/{actuador}"| MOSQ

    ENOTIF --> CAM
    CAM --> YOLO
    YOLO --> LEVID
    ENOTIF --> TG

    MBRIDGE -->|"Firebase Admin SDK"| RTDB
    LEVID -->|"Metadatos seguros"| RTDB
    RTDB <-->|"Polling / Estado Comandos"| FCMD
    RTDB <-->|"Triggers onValueWritten"| CF

    AUTH <--> UI_DASH
    RTDB <-->|"Suscripciones WebSocket en vivo"| UI_DASH
    RTDB <--> UI_MAP
    RTDB <--> UI_CAM
    UI_CTRL -->|"1. Callable HTTPS"| CF
    UI_CTRL -->|"2. Fallback LAN HTTP"| LGW
    LGW -->|"Publicación MQTT directa"| MOSQ
    LGW -->|"Proxy MJPEG / Evidencias autenticadas"| UI_CAM
```

---

## 2. Flujo de Telemetría en Tiempo Real

**Ruta:** `ESP32 -> MQTT (motosos/telemetria) -> MotoSOS_Bridge (mqtt_bridge.py) -> Firebase RTDB -> Cloud Functions (/vistas) -> MotoSOS_Web`

```mermaid
sequenceDiagram
    autonumber
    participant ESP as ESP32 (../HAL/app.py)
    participant MQTT as Broker MQTT
    participant BRIDGE as MotoSOS_Bridge (mqtt_bridge.py)
    participant RTDB as Firebase RTDB
    participant CF as Cloud Functions (projections.ts)
    participant WEB as MotoSOS_Web (useTelemetry / Dashboard)

    ESP->>ESP: Lee MPU6050 (G, inclinación), NTC (°C), GPS (lat, lon) y FSM
    ESP->>MQTT: Publica JSON en "motosos/telemetria"
    MQTT->>BRIDGE: Entrega mensaje a on_message()
    BRIDGE->>BRIDGE: validation.py sanitiza rangos, GPS y estado_emergencia
    BRIDGE->>RTDB: Actualiza /dispositivos/{id}/telemetria_actual y /estado_conexion
    BRIDGE->>RTDB: Si GPS es válido, actualiza /dispositivos/{id}/ultima_ubicacion_valida
    RTDB-->>CF: Trigger syncTelemetrySummary
    CF->>RTDB: Actualiza /vistas/telemetria_resumen/{id} (incluye estado_emergencia y actuadores)
    RTDB-->>WEB: Notifica listener WebSocket (useRealtimeResource)
    WEB->>WEB: Actualiza indicadores, gráficas, mapa GPS y rotación del casco 3D
```

---

## 3. Flujo de Emergencias, Cámara IP, Visión IA y Telegram

**Ruta:** `ESP32 -> MQTT (motosos/emergencia) -> MotoSOS_Bridge (emergency_notifier.py + mqtt_bridge.py) -> Cámara IP -> YOLOv8/EasyOCR -> Evidencia Local + Firebase RTDB + Telegram -> MotoSOS_Web`

```mermaid
sequenceDiagram
    autonumber
    participant ESP as ESP32 (MaquinaEmergencia)
    participant MQTT as Broker MQTT
    participant BRIDGE as mqtt_bridge.py
    participant NOTIF as emergency_notifier.py
    participant CAM as Cámara IP (camara_ip.py)
    participant IA as YOLOv8 + EasyOCR (vision_ia.py)
    participant RTDB as Firebase RTDB
    participant TG as Telegram Bot API
    participant WEB as MotoSOS_Web

    ESP->>ESP: Detecta impacto >= 2.8G o inclinación >= 55° -> Inicia PREALERTA (10 s)
    ESP->>ESP: Activa Buzzer y Vibrador en modo SEGURIDAD
    ESP->>MQTT: Publica PREALERTA en "motosos/emergencia" y ACK en "motosos/actuadores/estado"
    alt No se cancela en 10 s (ni por botón GPIO14 ni remoto)
        ESP->>ESP: Transiciona a EMERGENCIA_CONFIRMADA -> EMERGENCIA_NOTIFICADA
        ESP->>MQTT: Publica EMERGENCIA_CONFIRMADA en "motosos/emergencia" (con incidente_id)
        MQTT->>BRIDGE: Registra evento en /historial_emergencias/{incidente_id}
        MQTT->>NOTIF: Recibe evento confirmado y verifica deduplicación por incidente_id
        NOTIF->>CAM: Solicita captura JPEG (/shot.jpg o stream RTSP/MJPEG)
        CAM-->>NOTIF: Retorna imagen original (evidencias/emergencia_*.jpg)
        NOTIF->>IA: Ejecuta inferencia YOLOv8n + EasyOCR sobre la captura
        IA-->>NOTIF: Retorna objetos detectados, nivel de daño, placa OCR e imagen anotada (*_yolo.jpg)
        NOTIF->>RTDB: Registra metadatos en /evidencias/{id}, /historial_emergencias/{incidente_id} y /dispositivos/{id}/ultima_evidencia
        NOTIF->>TG: Envía mensaje de alerta + coordenadas Google Maps + fotografía anotada
        RTDB-->>WEB: Actualiza banner de emergencia, historial e imagen de evidencia IA
    else Cancelada dentro de la ventana de 10 s
        ESP->>ESP: Transiciona a ALERTA_CANCELADA y apaga Buzzer/Vibrador de seguridad
        ESP->>MQTT: Publica ALERTA_CANCELADA y estado de actuadores
        MQTT->>BRIDGE: Actualiza estado en Firebase RTDB
    end
```

---

## 4. Flujo de Control Remoto y Confirmación Hardware (End-to-End ACK)

**Ruta:** `MotoSOS_Web -> Cloud Functions / Pasarela LAN / RTDB (/comandos) -> MotoSOS_Bridge (firebase_commands.py) -> MQTT (motosos/comandos/{actuador}) -> ESP32 -> GPIO -> MQTT (motosos/actuadores/estado) -> MotoSOS_Bridge (mqtt_bridge.py) -> Firebase RTDB -> MotoSOS_Web`

```mermaid
sequenceDiagram
    autonumber
    participant WEB as MotoSOS_Web (ControlsPage / deviceCommands.ts)
    participant AUTH as Cloud Functions / Local Gateway
    participant RTDB as Firebase RTDB (/comandos y /actuadores_estado)
    participant FCMD as MotoSOS_Bridge (firebase_commands.py)
    participant MQTT as Broker MQTT
    participant ESP as ESP32 (../HAL/app.py + actuadores.py)
    participant MBRIDGE as MotoSOS_Bridge (mqtt_bridge.py)

    WEB->>AUTH: Envía orden {actuador, valor, request_id} con Firebase ID Token
    AUTH->>AUTH: Verifica rol (admin/operador), cuenta activa y versión de sesión
    AUTH->>RTDB: Escribe /comandos/{deviceId}/{actuador} con estado="PENDIENTE"
    FCMD->>RTDB: Detecta comando PENDIENTE y valida expiración (command_requests.py)
    FCMD->>MQTT: Publica JSON en "motosos/comandos/{actuador}"
    FCMD->>RTDB: Actualiza comando a estado="PUBLICADO_MQTT"
    MQTT->>ESP: Entrega comando al callback MQTT del ESP32
    ESP->>ESP: Valida duplicados por request_id y acciona pin GPIO (25, 26 o 27)
    ESP->>MQTT: Publica confirmación real en "motosos/actuadores/estado" (estado="EJECUTADO", request_id)
    MQTT->>MBRIDGE: Recibe confirmación de hardware y valida payload (validation.py)
    MBRIDGE->>RTDB: Actualiza /dispositivos/{id}/actuadores_estado/{actuador} y /comandos/{id}/{actuador} a "EJECUTADO"
    RTDB-->>WEB: Notifica a ControlsPage (coincide request_id y estado="EJECUTADO")
    WEB->>WEB: Desbloquea control y muestra confirmación real del hardware
```

---

## 5. Matriz de Responsabilidades y Fuentes de Verdad

| Dominio / Estado | Fuente de Verdad Primaria | Servicio Productor | Servicios Consumidores | Ruta Firebase RTDB / Tópico MQTT |
| :--- | :--- | :--- | :--- | :--- |
| **Aceleración, Inclinación, Temperatura, GPS** | Hardware ESP32 (`../HAL/sensores.py`) | `../HAL/app.py` -> `servidor/mqtt_bridge.py` | `MotoSOS_Web` (`useTelemetry`, `useGpsStatus`) | `motosos/telemetria` -> `/dispositivos/{id}/telemetria_actual` |
| **Estado de Emergencia y Ventana de Prealerta** | Máquina de Estados ESP32 (`../HAL/emergencia.py`) | `../HAL/app.py` -> `servidor/mqtt_bridge.py` | `emergency_notifier.py`, `MotoSOS_Web` | `motosos/emergencia` -> `/dispositivos/{id}/telemetria_actual` y `/historial_emergencias/{incidente_id}` |
| **Estado Físico de Actuadores (GPIO)** | Pines GPIO ESP32 (`../HAL/actuadores.py`) | `../HAL/app.py` -> `servidor/mqtt_bridge.py` | `MotoSOS_Web` (`ControlsPage`) | `motosos/actuadores/estado` -> `/dispositivos/{id}/actuadores_estado/{actuador}` |
| **Solicitudes de Control Remoto** | Solicitud autenticada del usuario en `MotoSOS_Web` | `Cloud Functions` / `local-command-gateway.mjs` | `servidor/firebase_commands.py` -> `ESP32` | `/comandos/{id}/{actuador}` -> `motosos/comandos/{actuador}` |
| **Evidencia Fotográfica y Análisis IA** | `MotoSOS_Bridge` (`camara_ip.py` + `vision_ia.py`) | `servidor/emergency_notifier.py` + `local_evidence.py` | `Telegram Bot`, `MotoSOS_Web` (`evidenceFiles.ts`) | `/evidencias/{id}`, `/dispositivos/{id}/ultima_evidencia` y archivos en `evidencias/*.jpg` |
| **Autenticación, Roles y Sesiones** | Firebase Auth Custom Claims + `/usuarios/{uid}` | `Cloud Functions` (`service.ts`) | `AuthContext.tsx`, `database.rules.json`, `local-command-gateway.mjs` | `/usuarios/{uid}` (`rol`, `bloqueado`, `acceso_bloqueado`, `version_sesion`) |
