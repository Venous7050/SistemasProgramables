# OMNISERVE

![Estado](https://img.shields.io/badge/estado-en--desarrollo-yellow)
![Semestre](https://img.shields.io/badge/semestre-ago--dic--2026-blue)
![Materia](https://img.shields.io/badge/materia-Sistemas%20Programables-orange)

> **Semestre:** ago-dic-2026
> **Materia:** Sistemas Programables — ISC TecNM León
> **Integrantes:**

| Nombre | Matrícula | Rol | GitHub |
|--------|-----------|-----|--------|
| Diego Jahzeel Mendez Martinez | 23240829 | 🔧 Firmware ESP32 🧠 Servidor Python/IA ☁️ Firebase/Interfaz | @Catu21 |
| Joshua Maximiliano Anguiano Contreras | 23240329 | 🔩 Hardware/Carcasa 📝 Documentación | @usuario |

---

## 📌 Descripción General

Explica en 2–3 oraciones:
- ¿A quién ayuda este proyecto?
- ¿Qué problema resuelve?
- ¿Cómo lo resuelve de forma diferente a lo que ya existe?

OmniServe ayuda a usuarios que requieren automatizar mecanismos físicos de servicio o dispensación sin depender del contacto manual, resolviendo el problema de la interacción física y la inestabilidad de los sensores ambientales tradicionales. A diferencia de las alternativas convencionales, lo resuelve integrando inteligencia artificial con reconocimiento facial para detonar rutinas de hardware (servomotores y relés) a través de una conexión MQTT blindada con un ESP32, garantizando una ejecución robusta y un registro de control en tiempo real en Firebase.

## 🏗️ Arquitectura del Sistema

![Arquitectura del sistema](Hardware/Arquitectura.png)

### Tópicos MQTT

| Tópico | Dirección | Descripción |
|--------|-----------|-------------|
| `omniserve/temp` | ESP32 → Broker | Lectura DHT11 |
| `omniserve/distancia` | ESP32 → Broker | Lectura Ultrasonico |
| `omniserve/peso` | ESP32 → Broker | Lectura HX711 |
| `proyecto/cam/frame` | ESP32-CAM → Broker | Frame de cámara |
| `proyecto/actuador1/cmd` | Broker → ESP32 | Comando actuador 1 |
| `proyecto/actuador2/cmd` | Broker → ESP32 | Comando actuador 2 |
| `proyecto/actuador3/cmd` | Broker → ESP32 | Comando actuador 3 |

---

## 🛠️ Hardware

| # | Componente | Tipo | Cantidad | Costo aprox. MXN |
|---|-----------|------|----------|-----------------|
| 1 | ESP32 DevKit | Microcontrolador | 1 | $120 |
| 2 | ESP32-CAM | Cámara | 1 | $130 |
| 3 | _Sensor 1_ | Sensor | 1 | |
| 4 | _Sensor 2_ | Sensor | 1 | |
| 5 | _Sensor 3_ | Sensor | 1 | |
| 6 | _Actuador 1_ | Actuador | 1 | |
| 7 | _Actuador 2_ | Actuador | 1 | |
| 8 | _Actuador 3_ | Actuador | 1 | |
| 9 | _Componente estrella_ | No convencional | 1 | |
| **Total** | | | | **< $800 MXN** |

### Diagrama de conexiones

> Inserta aquí una imagen que muestre cómo están conectados los componentes.
> Puede ser un diagrama hecho en cualquier herramienta (Fritzing, draw.io, Canva, foto del circuito, etc.).
> Guarda la imagen en `hardware/` y actualiza la ruta abajo.

![Diagrama de conexiones](Hardware/diagrama.png)
![Diagrama de conexiones](Hardware/circuito.jpeg)

---

## 💻 Software y Firmware

### Requisitos del servidor Python

```bash
pip install -r servidor/requirements.txt
```

### Cómo ejecutar el sistema completo

**1. Cargar firmware en la ESP32:
Abrir Thonny → conectar la ESP32 por USB → cargar el archivo main.py y las librerías de los sensores a la placa. (Asegúrate de que la IP del broker esté configurada en el código antes de subirlo). 

**2. Descargar el .html
Descargar el archivo omniserve.html, abrir una terminal en la carpeta que se descargo y ejecutar python -m http.server 8000

**3. Probar
En cualquier navegador ir a la url: http://localhost:8000/omniserve.html


### Librerías ESP32 (MicroPython - corren en la placa)

| Librería | Uso |
|----------|-----|
| `umqtt.simple` | Cliente MQTT en la ESP32 |
| `machine` | Control de pines GPIO (PWM para servos, I2C y pines digitales) |
| `network` | Conexión WiFi |
| `time` | Manejo de pausas (delays) y medición de tiempos |
| `dht` | Lectura del sensor de temperatura y humedad DHT11 |
| `hx711` | Lectura de la celda de carga para el peso |
| `mpu6050` | Lectura del acelerómetro y giroscopio (comunicación I2C) |
| `hcsr04` | Lectura de distancia del sensor ultrasónico |

### Librerías servidor Python (corren en la PC)

| Librería | Versión | Uso |
|----------|---------|-----|
| paho-mqtt | ≥ 1.6 | Cliente MQTT en el servidor |
| opencv-python | ≥ 4.8 | Procesamiento de imagen |
| firebase-admin | ≥ 6.0 | Escritura en Firestore |
| opencv-python | ≥ 4.8 | Modelo IA: haarcascade_frontalface_default.xml |

---

## 🧠 Inteligencia Artificial

- **Modelo:** OpenCV (Clasificador en cascada Haar - `haarcascade_frontalface_default.xml`).
- **Qué detecta:** Rostros humanos frontales en tiempo real a través de la transmisión de la cámara web.
- **Cómo toma decisiones:** Si detecta un rostro en pantalla, espera a que pase el tiempo de enfriamiento (4 segundos) y publica una secuencia escalonada de comandos MQTT para mover 2 servomotores a 90° y encender 4 relés, registrando el evento simultáneamente en Firebase.
- **Confianza mínima aceptada:** Alta (parametrizado con `minNeighbors=5` y `scaleFactor=1.1`, lo que exige al menos 5 detecciones superpuestas para confirmar un rostro y evitar falsos positivos).

---

## 🎥 Demostración

**Video demostrativo (YouTube):** [▶️ Ver video](https://youtu.be/QffapX81JiU)

### Fotos del prototipo final

![Prototipo 1](media/1.jpeg)

![Prototipo 2](media/2.jpeg)

---

## 📋 HAL — Hardware Abstraction Layer

| # | Componente | Tipo | Pin ESP32 | Tópico Publicación | Tópico Suscripción | Unidad | Rango |
| :-: | :--- | :--- | :--- | :--- | :--- | :-: | :-: |
| 1 | DHT11 | Sensor | GPIO 4 | `omniserve/temp`, `omniserve/hum` | - | °C, % | 0-50 °C / 20-80 % |
| 2 | Ultrasónico (HC-SR04) | Sensor | GPIO 13, 34 | `omniserve/dist` | - | cm | 2-400 |
| 3 | HX711 (Celda de carga) | Sensor | GPIO 35, 32 | `omniserve/peso` | - | g | 0-5000 |
| 4 | Bomba 1 / Relé 1 | Actuador | GPIO 26 | - | `omniserve/rele1/cmd` | - | 0 (ON) / 1 (OFF) |
| 5 | Bomba 2 / Relé 2 | Actuador | GPIO 27 | - | `omniserve/rele2/cmd` | - | 0 (ON) / 1 (OFF) |
| 6 | Bomba 3 / Relé 3 | Actuador | GPIO 14 | - | `omniserve/rele3/cmd` | - | 0 (ON) / 1 (OFF) |
| 7 | Bomba 4 / Relé 4 | Actuador | GPIO 23 | - | `omniserve/rele4/cmd` | - | 0 (ON) / 1 (OFF) |
| 8 | Servo 1 | Actuador | GPIO 18 | - | `omniserve/servo1/cmd` | ° | 0-180 |
| 9 | Servo 2 | Actuador | GPIO 19 | - | `omniserve/servo2/cmd` | ° | 0-180 |

---

## 🔥 Esquema Firebase

```text
/omniserve_logs/{doc_id}/
    evento: "Rostro detectado"
    accion: "Activacion: 2 Servos (90), 4 Reles (ON)"
    timestamp: "2026-11-23 22:30:00"
```

### Reglas de seguridad de Firestore
![Reglas de Firestore](media/reglas_firestore.png)


---

## ⚠️ Retos técnicos encontrados

_(Llenar al finalizar el proyecto — esta sección alimenta las conclusiones del reporte)_

1.
2.
3.

---

### ⚡ Lógica de Control de Relés (Activos en Bajo / Active-Low)

Los módulos de relés que controlan las 4 bombas operan con **lógica inversa (activos en bajo / active-low)**:

* **Encender bomba (`ON`):** Se envía el valor **`0`** (`LOW`) al tópico correspondiente (`omniserve/rele1/cmd` a `omniserve/rele4/cmd`). Al recibir `0`, el relé cierra el circuito y activa la bomba. Por esta razón, cuando el servidor (`servidor/ia/main_ia.py`) detecta un rostro, publica `"0"` en los relés y registra el evento en Firestore como `4 Reles (ON)`.
* **Apagar bomba (`OFF`):** Se envía el valor **`1`** (`HIGH`) al mismo tópico para abrir el circuito y cortar la alimentación de la bomba.

**¿Cómo se apagan las bombas?**
El apagado se gestiona desde la **interfaz web (`interfaz/omniserve.html`)** conectada por MQTT sobre WebSockets:
1. **Apagado automático por temporizador:** Durante la preparación de una bebida (`prepare()`), cada bomba permanece encendida (`"0"`) únicamente durante los segundos configurados en la receta. Al cumplirse el tiempo de cada paso, el bloque `finally` ejecuta `actuate(s, false)`, publicando automáticamente **`"1"`** en `omniserve/releX/cmd` para detener el flujo.
2. **Paro manual / de emergencia:** Si el usuario presiona **"Detener"** durante la preparación (`abortNow()`) o el botón **"Parar todo"** en Ajustes (`stopAll()`), la interfaz publica de inmediato **`"1"`** en los 4 tópicos de relés (`omniserve/rele1/cmd` a `omniserve/rele4/cmd`).

*Sistemas Programables · ISC TecNM León · ago-dic-2026*