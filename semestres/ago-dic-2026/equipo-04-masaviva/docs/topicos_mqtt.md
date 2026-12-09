<!--
==============================================================================
 Proyecto:    MasaViva - Incubadora inteligente de masa madre con IoT e IA
 Archivo:     docs/topicos_mqtt.md
 Objetivo:    Documentar todos los tópicos MQTT del sistema: quién publica,
              quién escucha, qué formato lleva cada mensaje y para qué sirve.
 Integrantes: Juan Pablo Mateo Vázquez Ortega       No. control: 23240446
              Diego Alejandro Morales Vega          No. control: 22240344
              Christopher Leonardo Troncoso Ponce   No. control: 23240378
 Materia:     Sistemas Programables - Instituto Tecnológico de León
 Grupo:       7D            Maestra: Tapia Ibarra Ma Verónica
 Fecha:       Diciembre 2026
==============================================================================
-->
# Tópicos MQTT de MasaViva

**Bróker:** `test.mosquitto.org`
- Puerto `1883` (MQTT normal): lo usan el ESP32, la ESP32-S3 CAM y el servidor de IA.
- Puerto `8081` (WebSocket seguro, `wss://`): lo usa la interfaz web desde el navegador.

Todos los tópicos empiezan con `masaviva/`. Para ver todo en MQTT Explorer basta con suscribirse a `masaviva/#`.

## Sensores (los publica el ESP32 principal cada 3 s)

| Tópico | Ejemplo de mensaje | Descripción |
|---|---|---|
| `masaviva/sensor/temp` | `25` | Temperatura del DHT11 en °C |
| `masaviva/sensor/hum` | `60` | Humedad relativa del DHT11 en % |
| `masaviva/sensor/dht` | `25 C \| 60 %` | Temperatura y humedad juntas (para la app del celular) |
| `masaviva/sensor/luz` | `4%` | Luz que ve el LDR |
| `masaviva/sensor/tapa` | `CERRADA` | `ABIERTA` si la luz pasa del 75 %. Con el foco prendido manda `MODO OBSERVACION` y no se revisa |
| `masaviva/sensor/crecimiento` | `45% (12.0 cm)` | % de crecimiento de la masa y distancia del HC-SR04 |
| `masaviva/sensor/rele` | `ON (AUTO)` | Estado del calefactor y modo del relé |
| `masaviva/sensor/foco` | `ON (175 s)` / `OFF` | Estado del foco y segundos que le faltan para apagarse solo |
| `masaviva/estado` | `FERMENTACION OPTIMA (24-28C)` | Estado general de la incubadora |
| `masaviva/accion` | `IA: falta poco -> aviso + LED amarillo` | Confirmación de lo que hizo el actuador (IA o foco). La interfaz lo muestra en "Última acción" |

## Cámara (ESP32-S3 CAM)

| Tópico | Publica | Mensaje | Descripción |
|---|---|---|---|
| `masaviva/camara/foto` | ESP32-S3 CAM | JPEG en binario | Foto del frasco cada 15 s o bajo pedido |
| `masaviva/camara/estado` | ESP32-S3 CAM | `CAMARA EN LINEA` | Avisos y errores de la cámara |
| `masaviva/camara/tomar` | Interfaz web / ESP32 principal | `foto` | Pide una foto en ese momento. El ESP32 la pide sola 1.5 s después de prender el foco |

## Inteligencia artificial (Servidor en Python)

| Tópico | Publica | Mensaje | Descripción |
|---|---|---|---|
| `masaviva/ia/prediccion` | Servidor IA | JSON (ver abajo) | Predicción de a qué hora estará lista la masa |
| `masaviva/control/ia` | Servidor IA | `NORMAL` / `PRONTO` / `LISTA` | **Orden al actuador**: el ESP32 suena el buzzer y parpadea un LED |
| `masaviva/ia/reiniciar` | Interfaz web | `1` | "La acabo de alimentar": el modelo empieza de cero |

Ejemplo del JSON de `masaviva/ia/prediccion`:

```json
{
  "estado": "PRONTO",
  "modelo": "HuberRegressor",
  "n": 42,
  "velocidad_pct_h": 31.2,
  "r2": 0.93,
  "confianza": "Alta",
  "pct_actual": 86.4,
  "minutos_faltan": 26.2,
  "hora_lista": "2026-12-02 14:35",
  "hora_lista_ts": 1796236500000,
  "temp_promedio": 25.1,
  "mensaje": "Estará lista en aprox. 0 h 26 min"
}
```

## Controles (los escucha el ESP32 principal)

| Tópico | Publica | Mensajes | Qué hace |
|---|---|---|---|
| `masaviva/control/rele` | Interfaz web / celular | `ON`, `OFF`, `AUTO` | Modo del calefactor. Aunque esté en `ON`, se apaga solo si pasa de 28 °C o falla el DHT11 |
| `masaviva/control/buzzer` | Interfaz web / celular | `ON` | Prueba del buzzer |
| `masaviva/control/foco` | Interfaz web | `ON`, `OFF` | Modo observación: prende el foco 3 min (se apaga solo), pide una foto y mientras tanto no cuenta la tapa como abierta |
| `masaviva/control/ia` | Servidor IA | `NORMAL`, `PRONTO`, `LISTA` | `PRONTO`: 2 pitidos + LED amarillo · `LISTA`: melodía + LED verde |
