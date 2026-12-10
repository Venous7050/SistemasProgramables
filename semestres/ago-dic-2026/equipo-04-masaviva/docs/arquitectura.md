<!--
==============================================================================
 Proyecto:    MasaViva - Incubadora inteligente de masa madre con IoT e IA
 Archivo:     docs/arquitectura.md
 Objetivo:    Explicar la arquitectura del sistema por capas (HAL, Servidor,
              Interfaz, Nube) y documentar la tabla HAL con cada componente,
              su clase de software y su conexión física al ESP32.
 Integrantes: Juan Pablo Mateo Vázquez Ortega       No. control: 23240446
              Diego Alejandro Morales Vega          No. control: 22240344
              Christopher Leonardo Troncoso Ponce   No. control: 23240378
 Materia:     Sistemas Programables - Instituto Tecnológico de León
 Grupo:       7D            Maestra: Tapia Ibarra Ma Verónica
 Fecha:       Diciembre 2026
==============================================================================
-->
# Arquitectura de MasaViva

## Capas

```mermaid
flowchart LR
  subgraph HAL["HAL (hardware)"]
    S["Sensores<br/>DHT11 · LDR · HC-SR04"] --> E["ESP32<br/>main.py + hal.py"]
    E --> A["Actuadores<br/>Relé K2+plancha · Relé K1+foco<br/>LEDs · Buzzer"]
    C["ESP32-S3 CAM<br/>OV2640 · MicroPython"]
  end
  subgraph NUBE["Nube"]
    B(("Bróker MQTT<br/>test.mosquitto.org"))
    F[("Firebase<br/>Realtime DB")]
  end
  subgraph SRV["Servidor (PC)"]
    IA["servidor_ia.py<br/>modelo_ia.py<br/>HuberRegressor"]
  end
  subgraph UI["Interfaz"]
    W["index.html<br/>dashboard web"]
  end
  E -- "sensores cada 3 s" --> B
  E -- "historial cada 15 s (HTTPS)" --> F
  C -- "foto JPEG" --> B
  B -- "crecimiento" --> IA
  IA -- "predicción JSON" --> B
  IA -- "orden PRONTO / LISTA" --> B
  B -- "orden" --> E
  W -- "control foco / relé / buzzer" --> B
  E -- "pide foto (modo observación)" --> B
  B -- "camara/tomar" --> C
  IA -- "predicciones (HTTPS)" --> F
  B <-- "WebSocket wss://" --> W
  F -- "historial" --> W
  F -- "historial" --> IA
```

**Ciclo Sensor → IA → Actuador:**
1. El HC-SR04 mide la altura de la masa (HAL → `SensorUltrasonico.distancia_cm()`).
2. El ESP32 lo convierte a % de crecimiento y lo publica en `masaviva/sensor/crecimiento`.
3. El servidor de IA entrena el modelo con cada lectura y predice a qué hora llegará al 100 %.
4. Si faltan pocos minutos (`PRONTO`) o ya llegó (`LISTA`), publica la orden en `masaviva/control/ia`.
5. El ESP32 recibe la orden y activa el buzzer y un LED (HAL → `Buzzer` y `Semaforo`), y confirma en `masaviva/accion`.

## Tabla HAL

La HAL está en `HAL/esp32_principal/hal.py`. `main.py` nunca toca `Pin`, `ADC` ni `PWM` directamente: solo usa estas clases. Los pines están en `config.py`.

| Componente | Clase HAL | Métodos | Pin(es) ESP32 | Tipo de señal | Alimentación |
|---|---|---|---|---|---|
| DHT11 (temp. y humedad) | `SensorDHT11` | `leer()` → `(temp, hum)` | GPIO 4 | Digital (1 hilo) | 3V3 |
| Módulo LDR (tapa) | `SensorLuz` | `porcentaje()` | GPIO 34 (ADC1, salida AO) | Analógica 0-3.3 V | 3V3 |
| HC-SR04 (altura de la masa) | `SensorUltrasonico` | `distancia_cm(muestras)` (mediana) | TRIG GPIO 5 · ECHO GPIO 18 | Pulso digital | 5 V (VIN) |
| Relé K2 + calefactor (plancha) | `Rele` | `encender()`, `apagar()`, `poner()` | GPIO 26 → IN2 | Digital, activo en bajo | 5 V (VIN), jumper JD-VCC puesto. Plancha en COM/NO de K2 |
| Relé K1 + foco (modo observación) | `Foco` (hereda de `Rele`) | `encender_por(s)`, `segundos_restantes()`, `revisar()` | GPIO 33 → IN1 | Digital, activo en bajo | Mismo módulo de 2 canales. Foco de 127 V en COM/NO de K1 |
| LEDs verde / amarillo / rojo | `Semaforo` | `poner(v, a, r)`, `parpadear(led)` | GPIO 14 / 27 / 12 | Digital | Resistencia 220-330 Ω |
| Buzzer pasivo | `Buzzer` | `sonar()`, `melodia_lista()`, `aviso_pronto()` | GPIO 25 | PWM | Desde el GPIO |
| Detector de brownout | `desactivar_brownout()` | - | Registro 0x3FF480D4 | - | - |
| Cámara OV2640 (en la ESP32-S3) | `CamaraOV2640` (`HAL/esp32s3_cam/main.py`, módulo `camera` de MicroPython) | `iniciar()`, `foto()` | XCLK 15, SIOD 4, SIOC 5, D0-D7: 11, 9, 8, 10, 12, 18, 17, 16, VSYNC 6, HREF 7, PCLK 13 | Paralelo 8 bits + SCCB | ESP32-S3 (USB 5 V) |

Todas las tierras (GND) van unidas. El lado de potencia de los dos relés (COM / NO) lleva 127 VAC: K2 a la plancha y K1 al foco. Se usa NO para que, si el ESP32 se reinicia, los dos queden apagados.

> El GPIO 33 del foco se eligió porque estaba libre y sirve como salida. Si el cable de IN1 quedó en otro pin, solo se cambia `PIN_FOCO` en `config.py`.
