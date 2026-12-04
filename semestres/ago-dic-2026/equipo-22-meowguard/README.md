# 🐱 MEOWGUARD — Sistema Robótico Autónomo de Detección y Control de Plagas

![Semestre](https://img.shields.io/badge/semestre-ago--dic--2026-blue)
![Materia](https://img.shields.io/badge/materia-Sistemas%20Programables-orange)

> **Semestre:** agosto–diciembre de 2026  
> **Materia:** Sistemas Programables — ISC TecNM León  
> **Integrantes:**

| Nombre | Matrícula | Rol | GitHub |
|---|---|---|---|
| Mónica Moreno Torres | 23241119 | 🌐 Interfaz web, Firebase y MQTT Dash · 🧠 Datos de visión · 📝 Documentación | [@momots-bit](https://github.com/momots-bit) |
| Leonardo Gael Niño Cabrera | 23240382 | 🔧 Diseño mecánico, impresión 3D y montaje del carrito | [@gaelamigo745](https://github.com/gaelamigo745)|

[Repositorio del equipo](https://github.com/momots-bit/SistemasProgramables/tree/main/semestres/ago-dic-2026/equipo-22-meowguard) · [Video de demostración](https://youtu.be/grXrqYfJ284) · [Reporte final en PDF](docs/MEOWGUARD_Reporte_Final_Corregido2.pdf)

---

## 📌 Descripción General

**MEOWGUARD** es un prototipo de carrito 4WD con estética felina orientado a la detección de plagas. El ESP32 permite conducirlo desde una página web, MQTT o Firebase y navegar de forma autónoma con un ultrasónico frontal. En la computadora, YOLO11n reconoce ratas, cucarachas, estanterías y personas en fotografías, video de la webcam o capturas JPEG de la ESP32-CAM.

El firmware controla la tracción y registra distancia frontal, batería y estado del vehículo. La visión funciona como un proceso separado y entrega detecciones en JSON. La atomización automática y los mapas de calor corresponden al diseño inicial.

---



### Tópicos MQTT del ESP32

El ESP32 aloja el broker local en `192.168.4.1:1883`. Usa MQTT 3.1.1 con QoS 0 y funciona dentro de la red local. Los tópicos coinciden con el [esquema de comunicaciones](firebase/esquema.md) y con `mqtt_config.py`.

| Tópico | Dirección | Descripción |
|---|---|---|
| `meowguard/705e4af9/cmd` | Cliente → ESP32 | Comandos de movimiento, modo y parada |
| `meowguard/705e4af9/power/set` | Cliente → ESP32 | Potencia solicitada de 0 a 100 |
| `meowguard/705e4af9/status` | ESP32 → Cliente | Estado general en JSON |
| `meowguard/705e4af9/power` | ESP32 → Cliente | Potencia actual |
| `meowguard/705e4af9/front` | ESP32 → Cliente | Distancia frontal en cm o `null` |
| `meowguard/705e4af9/battery` | ESP32 → Cliente | Voltaje de batería o `null` |

Los comandos incluyen `f`, `b`, `l`, `r`, `s`, `stop`, `manual` y `auto`. Consulta la [Guía de MQTT](interfaz/MQTT_DASH.md)para configurar los controles.

### Firebase y ESP32-CAM

Firebase funciona por HTTPS REST. El firmware publica telemetría en `sensores.json` y consulta órdenes en `actuadores/motores.json`. Requiere Wi-Fi con internet y permisos de base de datos. Consulta la [Guía de Firebase](firebase/FIREBASE.md) para la configuración.

La ESP32-CAM sirve archivos JPEG en el endpoint `/capture`. La computadora consulta ese endpoint y ejecuta YOLO11n.

---

## 🛠️ Hardware

| Componente | Función |
|---|---|
| ESP32 con MicroPython | Navegación, control, telemetría y punto de acceso |
| ESP32-CAM AI-Thinker con OV2640 | Capturas JPEG por Wi-Fi |
| HC-SR04 | Medición ultrasónica frontal |
| Puente H L298N y motorreductores del chasis 4WD | Tracción diferencial en dos canales |
| Batería Li-ion 2S y divisor de 100 kΩ / 22 kΩ | Alimentación y medición de voltaje |
| Base, carcasa y soportes impresos en 3D | Estructura y montaje del carrito |

### Fabricación por impresión 3D

Fabricamos toda la estructura de MEOWGUARD mediante impresión 3D, incluidos la base, la carcasa y los soportes. El equipo también diseñó e imprimió el adaptador que une las llantas con los ejes de los motorreductores.

| Pieza | Material y color |
|---|---|
| Base estructural | PETG Rapid negro |
| Carcasa | PETG Rapid naranja |
| Detalles de la cara | Tonos naranjas, blancos y cafés |

Consulta el [registro de evidencias](hardware/impresion_3d/README.md) para la documentación del adaptador y del montaje.

### Cableado y navegación

| Función | GPIO del ESP32 de navegación |
|---|---|
| Motor izquierdo adelante / atrás | 13 / 33 |
| Motor derecho adelante / atrás | 27 / 32 |
| Ultrasónico TRIG / ECHO | 25 / 26 |
| Batería, mediante divisor | 34 |

El automático reduce potencia bajo 75 cm, detiene a 20 cm o menos y retrocede hasta confirmar 50 cm al frente o ausencia de eco según su política. La reversa normal dura como máximo 3000 ms; después espera detenido si aún no hay separación. Gira por tramos de 350 ms con pausas de 180 ms y hasta 16 intentos por ronda. La recuperación contempla una reversa corta de hasta 650 ms y, en otra etapa, un avance de hasta 600 ms con corte temporal a 10 cm. Finalmente queda detenido si se agota la recuperación.

Tres muestras consecutivas sin eco se interpretan como espacio libre supuesto, con avance de precaución. Esto no prueba que el camino esté libre. No hay sensor trasero. Lecturas inválidas o desactualizadas detienen el automático. La batería usa un divisor de 100 kΩ/22 kΩ y calibración; no conectar el pack directamente al GPIO. El porcentaje es orientativo por voltaje. Verificar montaje y alimentación antes de mover el vehículo.

---

## 💻 Software y Firmware

### Estructura del proyecto

- `main.py`: aplicación MicroPython y página web integrada.
- `navigation.py`, `control.py`, `battery.py`: navegación, órdenes/potencia y configuración de batería.
- `mqtt_control.py`, `mqtt_config.py`: broker y tópicos MQTT locales.
- `firebase_sync.py`, `firebase_config.py`, `firebase_ca.py`: comunicación HTTPS con Firebase.
- `wifi_connection.py`: conexión Wi-Fi y reintentos.
- `firmware_ligero/`: versión generada para cargar al ESP32, con `app.py`, cargador `main.py` e `index.html`.
- `build_light_firmware.py`: genera el paquete ligero; `build_firmware.py` genera la versión unificada de compatibilidad.
- `vision/`: preparación de datos, entrenamiento, detección y firmware de ESP32-CAM.
- `test_*.py`: pruebas de lógica en computadora.
- `prueba_bateria.py` y `prueba_rc522/`: pruebas independientes; RFID no está integrado a la navegación.
- `FIREBASE.md`, `MQTT_DASH.md`, `MEMORIA.md`: guías detalladas.

### Instalar dependencias en la computadora

Para instalar las dependencias necesarias para ejecutar el sistema de visión artificial, se requiere Python 3.13 y PowerShell 7.

Desde la raíz del repositorio, ejecuta:

```powershell
cd servidor

python -m venv vision/.venv

vision/.venv/Scripts/python.exe -m pip install --upgrade pip

vision/.venv/Scripts/python.exe -m pip install torch torchvision --index-url https://download.pytorch.org/whl/cpu

vision/.venv/Scripts/python.exe -m pip install -r requirements.txt
```

Para iniciar el proceso de preparación y entrenamiento del modelo:

```powershell
pwsh -NoProfile -File vision/ejecutar.ps1
```

Las instrucciones detalladas de entrenamiento, detección y conexión con la ESP32-CAM se encuentran en [servidor/vision/README.md](servidor/vision/README.md).

Estas dependencias se instalan en la computadora. El ESP32 utiliza MicroPython y la ESP32-CAM se programa mediante Arduino IDE.

### Ejecutar el carrito con ESP32

1. Usa la carpeta `firmware_ligero/` o extrae `MEOWGUARD_firmware_ligero.zip`.
2. Edita `WIFI_SSID`, `WIFI_PASSWORD`, `FIREBASE_URL` y, si corresponde, `FIREBASE_AUTH_TOKEN` al inicio de `firmware_ligero/main.py`. Sin credenciales de estación, los controles locales siguen disponibles y Firebase espera configuración.
3. Con Thonny conectado al intérprete MicroPython del ESP32, copia **todos** los archivos `.py` y `index.html` del paquete a la raíz de la placa. No basta con copiar el cargador `main.py`.
4. Reinicia con Ctrl+D. El vehículo arranca detenido en manual.
5. Conecta el teléfono o la PC al Wi-Fi `MEOWGUARD` con la contraseña configurada en el firmware y abre la IP indicada en consola, normalmente `http://192.168.4.1/`.
6. Usa Manual, Automático, potencia y PARADA. En manual hay que renovar las órdenes: vencen a los 650 ms. El ultrasónico es informativo en manual; no bloquea la conducción.

Para regenerar el paquete desde los fuentes:

```powershell
python build_light_firmware.py
```

Este comando sobrescribe los archivos generados; configura las credenciales después de generarlos. No ejecutes `python main.py` en la PC: utiliza módulos exclusivos de MicroPython.

### Ejecutar visión

Desde la raíz del repositorio, abre PowerShell y ejecuta:

```powershell
cd servidor
```

Para probar con la cámara web de la computadora:

```powershell
vision/.venv/Scripts/python.exe vision/detectar.py --webcam 0 --model vision/runs/piloto/weights/best.pt --confidence 0.15 --interval 0 --preview
```

Para probar con una imagen:

```powershell
vision/.venv/Scripts/python.exe vision/detectar.py --image C:/ruta/foto.jpg --model vision/runs/piloto/weights/best.pt --preview
```

Para probar con la ESP32-CAM:

```powershell
vision/.venv/Scripts/python.exe vision/detectar.py --camera http://192.168.1.50/capture --model vision/runs/piloto/weights/best.pt --preview
```

Sustituye la dirección IP por la que indique la ESP32-CAM.

Para conocer el procedimiento completo de preparación de datos y entrenamiento, consulta la [guía de visión](servidor/vision/README.md).

## 📊 Entrenamiento y Resultados

El piloto de YOLO11n usó 231 imágenes de entrenamiento, 60 de validación y 64 de prueba. Se entrenó durante ocho épocas a 320 px. Una imagen puede aportar a más de una clase.

| Clase | Origen de las imágenes | Imágenes de entrenamiento con la clase | mAP50 del piloto |
|---|---|---:|---:|
| Rata | Fotogramas sintéticos de `adR6x/pest_detection_dataset` | 64 | 16.2% |
| Cucaracha | Fotogramas sintéticos de `adR6x/pest_detection_dataset` | 74 | 34.5% |
| Estantería | Open Images, etiquetas Shelf y Bookcase | 64 | 21.2% |
| Humano | Open Images, etiqueta Person | 64 | 24.4% |

En el conjunto de prueba del piloto se obtuvo **24.1% de mAP50** y **10.7% de mAP50–95**. Las cifras corresponden al conjunto del piloto. Consulta los orígenes y el entrenamiento en la [guía de visión](vision/README.md). Los registros locales son `vision/data/piloto64/resumen.json` y `vision/runs/piloto/metricas_test.json`.

### Broker MQTT

MEOWGUARD utiliza un broker MQTT local integrado en el
firmware del ESP32. Este broker permite la comunicación
entre el carrito y aplicaciones externas, como MQTT Dash.

La conexión se realiza mediante la red de acceso del ESP32:

- Dirección IP: 192.168.4.1
- Puerto: 1883
- Protocolo: MQTT 3.1.1
- QoS: 0
- Alcance: red local

No se utiliza un broker externo como Mosquitto.
El ESP32 administra directamente las publicaciones,
suscripciones y comandos de movimiento.

### Pruebas de software

```powershell
python -m unittest discover -v
```

El 2 de diciembre de 2026 pasaron las 181 pruebas de lógica. Cubren simulaciones y comunicación local en computadora. Las fotografías y el video del reporte documentan el montaje y la demostración del prototipo.

### Funciones fuera del alcance de la implementación final

El diseño inicial contemplaba dos sensores infrarrojos. Sin embargo, estas funciones no fueron integradas
al firmware definitivo.

Por lo tanto, la detección de obstáculos para la navegación se realiza mediante el sensor ultrasónico
HC-SR04 frontal. 
