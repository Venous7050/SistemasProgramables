<!--
============================================
Proyecto:    AuraGuard - Sistema de Seguridad Transportable
Archivo:     README.md
Objetivo:    Documentar la arquitectura distribuida HAL de 3 nodos, instalacion de
             dependencias, flujo de vision artificial/MQTT y ejecucion del sistema.
Integrantes: Equipo 03 - Andre Alessandro Gonzalez Paulin (23240369), Victor (23240496)
============================================
-->

# Proyecto: AuraGuard (Versión Final)

**Sistema de Seguridad Transportable (Monitoreo, Alerta y Bloqueo) — ESP32-CAM + IA + Web**

---

## Descripción General

**AuraGuard** es un prototipo de domótica y seguridad inteligente diseñado para la protección perimetral y el control de accesos. El sistema integra sensores físicos, tres nodos microcontroladores independientes alimentados por **3 Powerbanks aisladas**, una cámara **ESP32-CAM**, un **servidor Python con OpenCV (reconocimiento facial biométrico multiescala)** y un **panel web en tiempo real conectado a Firebase** para distinguir entre **personas autorizadas e intrusos**, activando actuadores locales de potencia y mecánicos mientras registra evidencias en la nube.

El sistema trabaja con **cinco componentes principales**:

* **ESP32 Principal (sensores y relé de potencia):** PIR, ultrasónico, receptor IR, zumbador y módulo relé con aislamiento galvánico conectado a un **foco disuasivo de 127 V AC (7.5 W)** (alimentada con **Powerbank 1**). Al detectar presencia, avisa por MQTT y solicita captura a la cámara.
* **ESP32-CAM:** captura fotogramas (`320×240`) y los publica en `auraguard/cam/frame` (alimentada con **Powerbank 2**).
* **ESP32 Persiana (actuador mecánico dedicado):** nodo independiente alimentado con su propia **Powerbank 3** que controla un **servomotor MG995 de 360°** (`GPIO 13`) suscrito a `auraguard/actuadores/servo/cmd` para bajar y subir una persiana física sin provocar caídas de voltaje.
* **Servidor Python (PC):** recibe el frame, normaliza iluminación con **CLAHE** y valida la identidad mediante un comparador biométrico multiescala (**HOG + LBP espacial 4×4 + franja periocular + Estructura Z-Score**). Publica de forma simultánea la decisión en `auraguard/actuadores/alarma/cmd` y `auraguard/actuadores/servo/cmd`, y sincroniza los datos con Firebase.
* **Panel Web (`web/index.html`):** dashboard conectado a Firebase Realtime Database para armar/desarmar el sistema, monitorear sensores en vivo, registrar personas autorizadas (15 muestras guiadas) y gestionar el historial de evidencias.

---

## Arquitectura del Sistema

```text
Sensores (PIR / Ultrasónico / IR)
       |
  ESP32 Principal ──MQTT──> Mosquitto <──MQTT── Servidor Python (OpenCV + IA)
  (Powerbank 1)           (broker local)            |          |
       ▲                         ▲                  |          ├──> Firebase RTDB
       |                         |                  |          |    (Evidencias / Estado)
       |                    ESP32-CAM ──frame──> auraguard/cam/frame   |
       |                  (Powerbank 2)             |                  ▼
       |                                            |            Panel Web (index.html)
       ├── auraguard/actuadores/alarma/cmd = ON <───┤            (Control y Registro Facial)
       |   (relé foco 127 V AC + zumbador)          |
       |                                            |
  ESP32 Persiana <── auraguard/actuadores/servo/cmd = BAJAR / SUBIR
  (Powerbank 3 — servomotor MG995 360°)
```

**Flujo:** sensor detecta → la ESP32 principal pide foto → la ESP32-CAM publica el frame → el servidor evalúa identidad facial → si es autorizado mantiene alarma apagada (o sube persiana y apaga foco); si es intruso enciende el foco de 127 V AC, baja la persiana con el MG995 y sube evidencia a Firebase.

---

## Tabla HAL

| # | Componente | Tipo | Pin | Tópico publicación | Tópico suscripción | Unidad | Nodo / Alimentación |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| 1 | Sensor PIR HC-SR501 | Sensor | `GPIO 13` | `auraguard/sensores/pir` | — | binario | ESP32 Principal (Powerbank 1) |
| 2 | Ultrasónico HC-SR04 | Sensor | `TRIG 12 / ECHO 14` | `auraguard/sensores/distancia` | — | cm | ESP32 Principal (Powerbank 1) |
| 3 | Receptor IR VS1838B | Sensor | `GPIO 19` | `auraguard/sensores/ir` | — | código NEC | ESP32 Principal (Powerbank 1) |
| 4 | Servomotor MG995 360° (Persiana) | Actuador | `GPIO 13` | `auraguard/actuadores/servo/estado` | `auraguard/actuadores/servo/cmd` | BAJAR / SUBIR | ESP32 Persiana (Powerbank 3) |
| 5 | Zumbador pasivo | Actuador | `GPIO 15` | `auraguard/actuadores/zumbador/estado` | `auraguard/actuadores/zumbador/cmd` | on/off (2 kHz) | ESP32 Principal (Powerbank 1) |
| 6 | Módulo relé HW-383 + Foco 127 V AC | Actuador | `GPIO 18` (`COM/NC`) | `auraguard/actuadores/rele/estado` | `auraguard/actuadores/rele/cmd` | on/off (127 V AC) | ESP32 Principal (Powerbank 1 + Red AC) |
| 7 | Alarma (foco 127 V + zumbador + persiana) | Actuador | — | `auraguard/actuadores/alarma/estado` | `auraguard/actuadores/alarma/cmd` | on/off | ESP32 Principal + ESP32 Persiana |
| 8 | Armado del sistema | Estado | — | `auraguard/estado/sistema` | `auraguard/sistema/cmd` | texto | Servidor / Nodos ESP32 |
| 9 | ESP32-CAM OV2640 | Cámara | internos | `auraguard/cam/frame`, `auraguard/estado/cam` | `auraguard/cam/cmd` | imagen | ESP32-CAM (Powerbank 2) |

---

## Evidencia del Circuito Físico y Carcasa Final

*Montaje de componentes en protoboard para validación de hardware (Sprint 1).*

![Circuito del Sprint 1](evidencias/Cicuito.jpeg)

*Integración de las dos placas: ESP32 de sensores/actuadores + ESP32-CAM (Sprint 2).*

![Montaje Sprint 2](evidencias/MontajeSprint2.jpeg)

*Carcasa final ensamblada en madera con sensor PIR, ultrasónico HC-SR04, ESP32-CAM, foco disuasivo de 127 V AC y tercera ESP32 con servomotor MG995 de 360° para la persiana, alimentados por 3 Powerbanks independientes.*

![Carcasa Final](evidencias/carcasafina.jpeg)

---

## Evidencia: Reconocimiento Facial y Panel Web

*Panel web en vivo mostrando telemetría de sensores, estado de nodos y reconocimiento positivo de usuario autorizado.*

![Panel Web Autorizado](evidencias/PanelAutorizado.jpeg)

*Detección de intruso por la IA, activación automática de alarma (foco 127 V AC + descenso de persiana) y registro en el historial de evidencias en Firebase.*

![Panel Web Intruso](evidencias/Panelintruso.jpeg)

---

## Evidencia: Datos en Broker MQTT y Logs de Decisión

*Consola de Mosquitto mostrando los tópicos de sensores, estado y cámara.*

![Consola MQTT](evidencias/s2_cam_mqtt.jpg)


*Salida del servidor ( `servidor/logs/decisiones.log` ) durante la validación biométrica:*

```text
2026-12-01 [MQTT] Conectado al broker localhost:1883
2026-12-01 [ESTADO] Sistema ARMADO
2026-12-01 [ESTADO] ESP32-PRINCIPAL ONLINE
2026-12-01 [ESTADO] ESP32-CAM ONLINE
2026-12-01 [ESTADO] ESP32-PERSIANA ONLINE
...
2026-12-01 [FRAME] #42 320x240 -> [IA] Andre Paulin (86%) - ACCESO AUTORIZADO
2026-12-01 [FRAME] #89 320x240 -> [IA] INTRUSO (64%)
2026-12-01 [ACTUADOR] IA detecta intruso -> publico auraguard/actuadores/alarma/cmd = ON y auraguard/actuadores/servo/cmd = BAJAR
```

---

## Estructura del Repositorio

```text
equipo-03-Andre-Victor/
├── firmware/
│   ├── main.py             ← ESP32 principal (sensores PIR/HC-SR04/IR y relé foco 127 V AC)
│   ├── config.example.py   ← plantilla (el config.py real NO se sube)
│   ├── hal/                ← sensores.py y actuadores.py
│   ├── cam/                ← ESP32-CAM (main.py y camara.py)
│   ├── persiana/           ← ESP32 persiana (main.py para servomotor MG995 360°)
│   └── pruebas/            ← test de cámara, decodificador IR, versión Sprint 1
├── servidor/
│   ├── mqtt_bridge.py      ← recibe frames, evalúa identidad y publica a actuadores
│   ├── ia/detector.py      ← reconocimiento facial multiescala (HOG + LBP + Ojos + Z-Score)
│   ├── firebase_logger.py  ← sincronización de telemetría, usuarios y evidencias
│   ├── modelos/            ← plantillas biométricas y etiquetas generadas
│   ├── autorizados/        ← muestras faciales registradas (15 fotos/persona)
│   └── requirements.txt
├── web/
│   └── index.html          ← panel web en vivo, registro facial e historial
├── firebase/
│   └── reglas.json y esquema.md
├── docs/evidencias/        ← capturas y fotografías del proyecto
└── README.md
```

---

## Cómo Ejecutar

1. **Broker MQTT:** `"C:\Program Files\mosquitto\mosquitto.exe" -c C:\mosquitto.conf -v`
2. **ESP32 principal (sensores y foco 127 V AC):** subir `firmware/main.py`, la carpeta `hal/` y un `config.py` creado desde `config.example.py`. Conectar **Powerbank 1** antes de enchufar la clavija de `127 V AC` del foco.
3. **ESP32-CAM:** subir `firmware/cam/main.py` (como `main.py`), `camara.py` y su `config.py`, y energizar con **Powerbank 2**.
4. **ESP32 persiana (MG995 360°):** subir `firmware/persiana/main.py` (como `main.py`) con la IP del broker y energizar con **Powerbank 3** (con la persiana enrollada arriba).
5. **Servidor de IA:**
   ```bash
   cd servidor
   py -m pip install -r requirements.txt
   py mqtt_bridge.py
   ```
6. **Panel Web:** abrir `web/index.html` en el navegador.

---

## Estado Final del Proyecto

- [x] ESP32-CAM publicando frames por MQTT
- [x] ESP32 principal suscrita a tópicos de comando (relé foco 127 V AC, zumbador, alarma, sistema)
- [x] ESP32 persiana independiente suscrita a `auraguard/actuadores/servo/cmd` (servomotor MG995 360°)
- [x] Tres nodos ESP32 aislados eléctricamente mediante 3 Powerbanks independientes
- [x] Reconocimiento facial multiescala (autorizados vs. intrusos) con OpenCV
- [x] Detección → alarma (foco 127 V AC + persiana) probada de extremo a extremo
- [x] Decisiones de la IA, telemetría y evidencias sincronizadas en Firebase
- [x] Panel web completo con registro facial guiado y gestión de historial
- [x] Carcasa física terminada e integrada

---

## Equipo

**Equipo 03 — Sistemas Programables, ISC TecNM León (ago-dic 2026)**

| Integrante | Matrícula |
| :--- | :--- |
| Andre | 23240369 |
| Victor | 23240496 |

## Link Video Youtube
https://youtu.be/lUbyN8M2Vbc?si=RUUb2os071aqdBQX

