<!--
==============================================================================
 Proyecto:    MasaViva - Incubadora inteligente de masa madre con IoT e IA
 Archivo:     README.md
 Objetivo:    Presentar el proyecto, su estructura y explicar cómo instalar
              las dependencias y ejecutar todo el sistema.
 Integrantes: Juan Pablo Mateo Vázquez Ortega       No. control: 23240446
              Diego Alejandro Morales Vega          No. control: 22240344
              Christopher Leonardo Troncoso Ponce   No. control: 23240378
 Materia:     Sistemas Programables - Instituto Tecnológico de León
 Grupo:       7D            Maestra: Tapia Ibarra Ma Verónica
 Fecha:       Diciembre 2026
==============================================================================
-->
# MasaViva

**Incubadora inteligente de masa madre con IoT e Inteligencia Artificial**

| | |
|---|---|
| **Proyecto** | MasaViva |
| **Materia** | Sistemas Programables · Ing. en Sistemas Computacionales · Instituto Tecnológico de León |
| **Grupo** | 7D |
| **Maestra** | Tapia Ibarra Ma Verónica |
| **Integrantes** | Juan Pablo Mateo Vázquez Ortega (23240446) · Diego Alejandro Morales Vega (22240344 · `@Venous7050`) · Christopher Leonardo Troncoso Ponce (23240378) |
| **Video** | [Ver video demostrativo del prototipo](https://drive.google.com/file/d/1TNfv4120B0yffgpcdKOzJWIvZBOo1w3n/view?usp=sharing) |

## Objetivo

Construir una incubadora automatizada que mantenga la masa madre entre **24 y 28 °C**, mida cuánto ha crecido con un sensor ultrasónico y, con un modelo de **IA**, prediga a qué hora va a duplicar su tamaño. Todo se comunica por **MQTT**, el historial se guarda en **Firebase** y se monitorea desde una **interfaz web**.

## ¿Qué hace?

- Controla la temperatura con un relé y un calefactor (plancha de cabello desarmada), con histéresis y apagado de seguridad.
- Mide la altura de la masa con un HC-SR04 (mediana de 5 lecturas para quitar ruido).
- Detecta si la tapa está abierta con un LDR.
- Modo observación: prende un foco 3 min, pide una foto y mientras está prendido no cuenta la tapa como abierta.
- Toma fotos del frasco con una ESP32-S3 + OV2640 (MicroPython) y las manda por MQTT.
- Predice cuándo estará lista con **regresión lineal robusta (Huber, scikit-learn)** y, cuando falta poco, **activa el buzzer y los LEDs** (Sensor → IA → Actuador).
- Guarda el historial de sensores y predicciones en Firebase Realtime Database.
- Dashboard web con datos en vivo, foto, galería, predicción, gráfica y controles.

## Fotos del prototipo

<!-- FOTOS -->
| | |
|---|---|
| ![Tapa por dentro: HC-SR04, cámara y LDR](media/tapa_sensores.jpg) | ![Exterior con los LEDs de estado](media/exterior_leds.jpg) |
| Tapa por dentro: HC-SR04 apuntando al frasco, lente de la OV2640 y módulo LDR | Exterior de la incubadora con los 3 LEDs de estado |
| ![Frasco visto desde arriba](media/frasco_arriba.jpg) | ![Frasco dentro de la incubadora](media/frasco_dentro.jpg) |
| Frasco dentro de la incubadora, con papel aluminio en las paredes | Frasco dentro de la incubadora |
| ![Interior con aislante](media/interior_aislante.jpg) | |
| Interior de la incubadora con el aislante de aluminio | |

<!-- /FOTOS -->

## Estructura del repositorio

```
MasaViva/
├── README.md                  ← este archivo
├── requirements.txt           ← dependencias del servidor (pip)
├── .gitignore
├── HAL/                       ← capa de hardware (firmware MicroPython)
│   ├── esp32_principal/       ← ESP32 DevKit (Thonny)
│   │   ├── config.py          ← Wi-Fi, MQTT, Firebase, pines y parámetros
│   │   ├── hal.py             ← clases de sensores y actuadores (la HAL)
│   │   ├── main.py            ← lógica de control, foco, MQTT y Firebase
│   │   └── prueba_hardware.py ← prueba de cada componente sin Wi-Fi
│   └── esp32s3_cam/
│       └── main.py            ← cámara ESP32-S3 + OV2640 (clase CamaraOV2640)
├── servidor/                  ← servidor de IA en Python (corre en la PC)
│   ├── config_servidor.py     ← bróker, tópicos, Firebase y parámetros del modelo
│   ├── modelo_ia.py           ← modelo de predicción (HuberRegressor)
│   └── servidor_ia.py         ← escucha MQTT, predice, guarda y manda órdenes
├── interfaz/
│   └── index.html             ← dashboard web (MQTT por WebSocket)
└── docs/
    ├── arquitectura.md        ← diagrama del sistema y tabla HAL
    ├── topicos_mqtt.md        ← todos los tópicos MQTT
    ├── esquema_firebase.json  ← estructura de la base de datos
    └── fotos/                 ← fotos del prototipo final
```

## Arquitectura

```mermaid
flowchart LR
  S[Sensores<br/>DHT11 · LDR · HC-SR04] --> E[ESP32 + HAL]
  E --> A[Actuadores<br/>plancha · foco · LEDs · buzzer]
  E -- MQTT --> B((test.mosquitto.org))
  C[ESP32-S3 + OV2640] -- foto --> B
  E -- HTTPS --> F[(Firebase)]
  B --> IA[Servidor IA<br/>Python]
  IA -- orden PRONTO/LISTA --> B --> E
  IA --> F
  B <--> W[Interfaz web]
  F --> W
```

Más detalle (y la tabla HAL) en [`docs/arquitectura.md`](docs/arquitectura.md).


## Diagramas de Arquitectura y Hardware

| Arquitectura del Sistema | Conexiones y Esquemático |
|---|---|
| ![Arquitectura MasaViva](hardware/diagrama_arquitectura.png) | ![Conexiones MasaViva](hardware/diagrama_conexiones.png) |

## Hardware y Costos Estimados

| Componente | Cantidad | Costo aprox. (MXN) | Uso |
|---|---:|---:|---|
| ESP32 DevKit (MicroPython) | 1 | $140 | Placa principal (sensores, actuadores, MQTT y Firebase) |
| ESP32-S3 WROOM N16R8 + Cámara OV2640 | 1 | $280 | Captura periódica JPEG de la masa madre |
| Sensor DHT11 | 1 | $35 | Lectura de temperatura y humedad interna |
| Módulo LDR (salida AO) | 1 | $25 | Detección de apertura de tapa |
| Sensor ultrasónico HC-SR04 | 1 | $35 | Medición de crecimiento de la masa (mediana de 5 muestras) |
| Módulo relé de 2 canales (5 V) | 1 | $55 | Canal K2 (plancha calefactora) y canal K1 (foco de observación) |
| Plancha de cabello (calefactor) + foco 127 V | 2 | $160 | Control térmico y modo observación |
| 3 LEDs + 3 resistencias (220–330 Ω) + Buzzer pasivo | 7 | $30 | Semáforo de estado y alertas sonoras |
| Carcasa aislada con aluminio, frasco y cableado | 1 | $120 | Estructura física cerrada y segura |
| **Total estimado** | | **$880 MXN** | |

## Requisitos

| Parte | Qué se necesita |
|---|---|
| ESP32 principal | Firmware MicroPython para ESP32 · [Thonny](https://thonny.org) |
| ESP32-S3 + OV2640 | Firmware de **MicroPython para ESP32-S3 que traiga el módulo `camera`** (el MicroPython normal no lo trae) · Thonny |
| Servidor | **Python 3.10+** · las librerías de `requirements.txt` |
| Interfaz | Cualquier navegador (Chrome, Edge, Firefox) |
| Red | Wi-Fi de **2.4 GHz** con internet para las dos placas |
| Nube | Proyecto de Firebase con Realtime Database |

## Instalación

### 1. Clonar el repositorio

```bash
git clone https://github.com/Venous7050/SistemasProgramables.git
cd SistemasProgramables/semestres/ago-dic-2026/equipo-04-masaviva
```

### 2. Instalar las dependencias del servidor

```bash
python -m venv venv
# Windows:
venv\Scripts\activate
# Linux / macOS:
source venv/bin/activate

pip install -r servidor/requirements.txt
```

Esto instala `paho-mqtt` (MQTT), `requests` (Firebase), `numpy` y `scikit-learn` (modelo de IA).

### 3. Configurar Firebase

En la consola de Firebase → **Realtime Database → Reglas**, publicar:

```json
{ "rules": { "masaviva": { ".read": true, ".write": true } } }
```

Si se usa otro proyecto, cambiar la URL en `firmware/esp32_principal/config.py`, `servidor/config_servidor.py` e `interfaz/index.html`.

### 4. Cargar el firmware del ESP32 principal (Thonny)

1. Editar `firmware/esp32_principal/config.py` y poner el nombre y la contraseña del Wi-Fi.
2. En Thonny, guardar **en el ESP32** (Archivo → Guardar como → MicroPython device) estos 3 archivos con el mismo nombre: `config.py`, `hal.py` y `main.py`.
3. Presionar **EN** (reset). En la consola debe salir `Wi-Fi conectado` y `Conectado a MQTT`.

> Opcional: antes, correr `prueba_hardware.py` con **Run** para revisar cada componente (incluye el foco).

### 5. Cargar el firmware de la cámara (Thonny)

1. Flashear en la ESP32-S3 un firmware de MicroPython **con el módulo `camera`** (tiene que ser para ESP32-S3 y de preferencia con soporte de PSRAM, la placa es N16R8). (`mpy_cam-v1.27.0-ESP32_GENERIC_S3-SPIRAM_OCT`).
2. Editar `firmware/esp32s3_cam/main.py` y poner el nombre y la contraseña del Wi-Fi.
3. Guardarlo en la placa como `main.py` y presionar reset.
4. En la consola debe salir `Cámara iniciada: ...` y luego `Foto enviada: ... bytes`.


## Ejecución

Con las dos placas prendidas:

```bash
cd servidor
python servidor_ia.py           # modo normal (masa madre real)
python servidor_ia.py --demo    # modo demo: predice en segundos (para el video)
```

Luego abrir `interfaz/index.html` en el navegador (doble clic). Arriba a la derecha debe decir **MQTT conectado**.

**Orden recomendado:** ESP32 principal → ESP32-S3 cámara → `servidor_ia.py` → `index.html`.

### Prueba rápida del ciclo Sensor → IA → Actuador

1. Correr `python servidor_ia.py --demo`.
2. Poner un cartón debajo del HC-SR04 e irlo subiendo poco a poco (simula que la masa crece).
3. En la consola del servidor se ve la predicción; cuando faltan menos de 1 min sale `Orden al ESP32 -> PRONTO`.
4. El ESP32 da 2 pitidos y parpadea el LED amarillo; al llegar al 100 % suena la melodía y parpadea el verde.
5. En la interfaz aparece la acción en "Última acción".

## Tópicos MQTT (resumen)

| Tópico | Dirección | Uso |
|---|---|---|
| `masaviva/sensor/*` | ESP32 → todos | temp, hum, luz, tapa, crecimiento, relé, foco |
| `masaviva/estado` / `masaviva/accion` | ESP32 → todos | estado de la incubadora / última acción |
| `masaviva/camara/foto` | Cámara → interfaz | foto JPEG |
| `masaviva/camara/tomar` | Interfaz o ESP32 → cámara | pedir foto |
| `masaviva/ia/prediccion` | Servidor → interfaz | predicción (JSON) |
| `masaviva/ia/reiniciar` | Interfaz → servidor | "La acabo de alimentar" |
| `masaviva/control/ia` | Servidor → ESP32 | orden al actuador |
| `masaviva/control/rele` / `buzzer` / `foco` | Interfaz → ESP32 | controles manuales |

Lista completa en [`docs/topicos_mqtt.md`](docs/topicos_mqtt.md).

## Modelo de IA

- **Tipo:** aprendizaje supervisado, regresión lineal robusta (`sklearn.linear_model.HuberRegressor`).
- **Entrada:** tiempo (minutos) → **salida:** % de crecimiento.
- **Entrenamiento:** en línea, con la ventana de las últimas 2 h, cada 30 s.
- **Predicción:** hora en que el % llega a 100 (la masa duplicó su volumen).
- **Confianza:** coeficiente de determinación R² (Alta ≥ 0.8, Media ≥ 0.5, Baja < 0.5).
- **Por qué Huber:** el HC-SR04 da lecturas atípicas por rebotes en el frasco; la pérdida de Huber les quita peso y la recta sigue la tendencia real.

## Cómo se trabajó: 3 etapas y sus errores

### Etapa 1 · Estructura física

La primera estructura de la incubadora y las primeras pruebas de los sensores.

| Error | Qué pasaba | Cómo se arregló |
|---|---|---|
| La estructura no estaba pensada para calor | Al meter la plancha, el calor quedaba muy cerca del frasco y del cartón | Se rehízo para separar el calor del frasco y del cartón |
| Ultrasónico chueco | Si el HC-SR04 quedaba inclinado, las lecturas cambiaban aunque la masa no se moviera | Se montó derecho y centrado sobre el frasco |

### Etapa 2 · Conexiones, HAL, MQTT y Firebase

Se recableó la estructura, se agregó la fuente de calor y se programaron la HAL, MQTT y Firebase.

| Error | Qué pasaba | Cómo se arregló |
|---|---|---|
| El relé no hacía clic | Prendía el LED del módulo pero la bobina no recibía corriente: faltaba el jumper **JD-VCC** | Se puso el jumper y VCC a 5 V |
| La plancha no prendía | Estaba en **K2** pero el código mandaba la señal a **IN1** | La plancha quedó en K2 con su señal en IN2 (GPIO 26) |
| `Error al guardar en Firebase: -202` | El hotspot del celular estaba conectado pero **sin internet** (falla el DNS) | Usar una red con internet de verdad |
| El crecimiento brincaba de 28 % a 50 % | El HC-SR04 rebota en las paredes del frasco | Mediana de 5 lecturas en `SensorUltrasonico` y regresión de Huber en la IA |

### Etapa 3 · IA, cámara, foco e interfaz

El servidor de IA con su modo `--demo`, la cámara, el foco que pidió la maestra y el dashboard.

| Error | Qué pasaba | Cómo se arregló |
|---|---|---|
| Cámara sin memoria / `cam_hal: FB-OVF` | La foto no cabía en el búfer de la ESP32-S3 | La cámara se pasó a MicroPython y `CamaraOV2640.iniciar()` va probando tamaños más chicos (QVGA → QQVGA) y PSRAM o RAM hasta que uno sirva (falta probarlo en la placa) |
| El foco "abría" la tapa | Con el foco prendido el LDR veía mucha luz, creía que la tapa estaba abierta y apagaba el calefactor | Modo observación: el foco dura 3 min y mientras está prendido no se revisa la tapa |

## Problemas comunes

| Problema | Solución |
|---|---|
| El ESP32 no se conecta al Wi-Fi | La red debe ser de 2.4 GHz |
| `Error al guardar en Firebase: -202` | La red no tiene internet (falla el DNS) |
| El relé prende el LED pero no hace clic | Falta el jumper JD-VCC o VCC no está en 5 V |
| `No sirvió ...` en todos los tamaños de la cámara | Revisar el cable plano de la OV2640 y que el firmware sí traiga el módulo `camera` |
| La interfaz dice "Sin conexión" | Algunas redes bloquean el puerto 8081 (WebSocket); probar con datos del celular |
| El foco prende otra cosa | Revisar que IN1 vaya al GPIO 33 o cambiar `PIN_FOCO` en `config.py` |

> No subir contraseñas reales de Wi-Fi a GitHub: dejar los valores de ejemplo en `config.py` y en `firmware/esp32s3_cam/main.py`.
