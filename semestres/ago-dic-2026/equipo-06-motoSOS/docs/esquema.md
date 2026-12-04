# Esquema de Firebase Realtime Database

Moto-SOS usa **Realtime Database**, no Firestore. Los ejemplos siguientes son ficticios y sólo documentan tipos y relaciones; no deben importarse como datos reales.

```text
moto_sos/
├── telemetria_actual/
├── comandos/
├── solicitudes_comando/{uid}/{uuid}/
├── configuracion/control_bridge/
├── configuracion/telemetry_bridge/
├── actuadores_estado/{buzzer,vibrador,ventilador,cancelar}/
├── ubicacion_ultima_valida/
└── historico_accidentes/
    └── {id_generado_por_push}/
```

## Ejemplo ficticio

```json
{
  "moto_sos": {
    "telemetria_actual": {
      "fuerza_g": 1.08,
      "temperatura": 27,
      "bpm": 74,
      "ubicacion": "21.000000, -101.000000",
      "latitud": 21.0,
      "longitud": -101.0,
      "gps_disponible": true,
      "gps_ultima_confirmacion": 1793383200000,
      "gps_estado_actualizado": 1793383201200,
      "gps_estado": {
        "fix": true,
        "estado": "VALIDO",
        "satelites": 8,
        "hdop": 0.9,
        "edad_fix_seg": 1.2,
        "recibe_nmea": true,
        "estado_receptor": "FIX_VALIDO",
        "tipo_fix": 3,
        "satelites_visibles": 10,
        "satelites_en_uso": 8,
        "fecha_hora_utc": "2026-10-30T18:00:00Z",
        "fecha_hora_fix_utc": "2026-10-30T18:00:00Z"
      },
      "estado_alerta": "NORMAL",
      "emergencia_confirmada": false,
      "ultima_actualizacion": 1793383200000
    },
    "comandos": {
      "buzzer": "OFF",
      "ventilador": "OFF",
      "vibrador": "OFF",
      "cancelar": "OFF"
    },
    "actuadores_estado": {
      "buzzer": {
        "actuador": "buzzer",
        "valor": "ON",
        "estado": "EJECUTADO",
        "confirmacion": "LECTURA_SALIDA_GPIO",
        "salida_gpio": true,
        "actualizado": 1793383200000
      }
    },
    "ubicacion_ultima_valida": {
      "latitud": 21.0,
      "longitud": -101.0,
      "timestamp": 1793383200000,
      "origen": "GPS_ESP32",
      "calidad": "FIX_REPORTADO_POR_MODULO",
      "satelites": 8,
      "hdop": 0.9
    },
    "historico_accidentes": {
      "-ID_FICTICIO": {
        "timestamp": 1793383205000,
        "fecha_hora_local": "2026-10-30T12:00:05-06:00",
        "tipo": "EMERGENCIA_CONFIRMADA",
        "estado": "NOTIFICADO",
        "fuerza_g_reportada": 2.1,
        "temperatura": 27,
        "bpm": 74,
        "latitud": 21.0,
        "longitud": -101.0,
        "ubicacion_tipo": "GPS_ACTUAL",
        "analisis_ia": {
          "estado": "OK",
          "vehiculos": { "Automovil": 1 },
          "placas_candidatas": [
            {
              "texto": "ABC123",
              "confianza_ocr": 0.63,
              "verificada": false
            }
          ],
          "placas_verificadas": false,
          "aviso": "Ejemplo ficticio; no atribuye participación."
        },
        "telegram": {
          "mensaje": { "estado": "ENVIADO" },
          "foto": { "estado": "ENVIADA" }
        }
      }
    }
  }
}
```

## Escritura por proceso

| Proceso                       | Rutas principales                                                                                                          |
| ----------------------------- | -------------------------------------------------------------------------------------------------------------------------- |
| `servidor.mqtt_bridge`        | `telemetria_actual`, `ubicacion_ultima_valida`, `actuadores_estado`, `configuracion/telemetry_bridge`                       |
| `servidor.firebase_commands`  | Consume `solicitudes_comando`, escribe cadenas `comandos`, confirma publicación y auditoría; restablece `cancelar` a `OFF` |
| `servidor.emergency_notifier` | `telemetria_actual`, `historico_accidentes`                                                                                |

## Reglas

[`reglas.json`](reglas.json) documenta el subconjunto que consume el Bridge. La fuente completa y desplegable es `MotoSOS_Web/database.rules.json`: niega por defecto, autoriza lecturas según claims/permisos y permite únicamente crear solicitudes propias pendientes, con vigencia de 15 segundos. Incluso los administradores cliente no pueden escribir directamente `comandos`, resultados ni auditoría. El Firebase Admin SDK del servidor usa una cuenta de servicio y valida nuevamente la solicitud antes de publicar.

Las reglas incluidas se probaron con Emulator Suite. Los cambios del 4 de noviembre de 2026 para solicitudes RTDB y ACK no se desplegaron automáticamente; deben compararse, respaldarse y publicarse de forma coordinada. No importes los ejemplos ficticios anteriores como datos reales. El contrato de solicitudes, los estados de confirmación y el diagnóstico están en [docs/control_remoto.md](../docs/control_remoto.md).
