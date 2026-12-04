/*
 * PROYECTO: MotoSOS
 * MATERIA: Sistemas Programables
 * INTEGRANTES:
 * Alan Mauricio Martínez Coronado — 23240005
 * Emmanuel Alejandro García Silva — 23240007
 * Cristobal Guerrero Fernandez — 23240014
 * OBJETIVO: Verificar data safety mediante pruebas automatizadas.
 */
import { describe, expect, it } from 'vitest'
import { telemetrySchema, emergencyEventSchema } from '@/types/domain'
import { deriveGps, deriveEmergencyState, ageSeconds } from '@/utils/telemetryState'
describe('integridad de lecturas', () => {
  it('omite booleanos, coordenadas imposibles, infinitos y fechas futuras conservando sensores válidos', () => {
    const value = telemetrySchema.parse({
      bpm: true,
      temperatura: '24.0',
      fuerza_g: Infinity,
      latitud: 91,
      longitud: false,
      ultima_actualizacion: Date.now() + 3600000,
    })
    expect(value).toMatchObject({
      temperatura: 24,
      bpm: undefined,
      fuerza_g: undefined,
      latitud: undefined,
      longitud: undefined,
      ultima_actualizacion: undefined,
    })
    expect(telemetrySchema.parse({ bpm: 0 }).bpm).toBe(0)
    expect(emergencyEventSchema.parse({ id: 'bad', latitud: true }).latitud).toBeUndefined()
    expect(ageSeconds(Date.now() + 60000)).toBeNull()
  })
  it('clasifica el fix con su propia fecha, independientemente de la telemetría nueva', () => {
    const now = Date.now(),
      raw = {
        latitud: 21,
        longitud: -101,
        gps_disponible: true,
        gps_estado: { fix: true, edad_fix_seg: 0 },
        gps_ultima_confirmacion: now - 3600000,
        ultima_actualizacion: now,
      }
    expect(deriveGps(raw, null, now).classification).toBe('ULTIMA_POSICION_CONOCIDA')
    expect(deriveGps({ ...raw, gps_ultima_confirmacion: now }, null, now).classification).toBe(
      'POSICION_ACTUAL',
    )
    expect(
      deriveGps({ ...raw, gps_ultima_confirmacion: now - 172800000 }, null, now).classification,
    ).toBe('POSICION_CADUCADA')
    expect(deriveGps({ gps_estado: { estado: 'SIN_NMEA' } }, null, now).classification).toBe(
      'SIN_NMEA',
    )
    expect(deriveGps({ gps_estado: { fix: false } }, null, now).classification).toBe('SIN_FIX')
  })
  it('mantiene una emergencia confirmada cuando la telemetría envejece', () => {
    expect(deriveEmergencyState({ estado_alerta: 'EMERGENCIA_CONFIRMADA' }, true)).toBe(
      'EMERGENCIA_CONFIRMADA',
    )
    expect(deriveEmergencyState({ emergencia_confirmada: true }, true)).toBe(
      'EMERGENCIA_CONFIRMADA',
    )
    expect(deriveEmergencyState({ estado_alerta: 'NORMAL' }, true)).toBe('DESCONECTADO')
  })
  it('la pérdida de comunicación convierte el punto actual en histórico', () => {
    const now = Date.now()
    const telemetry = {
      latitud: 21,
      longitud: -101,
      gps_disponible: true,
      gps_estado: { fix: true, recibe_nmea: true, edad_fix_seg: 0 },
      gps_ultima_confirmacion: now,
      ultima_actualizacion: now,
    }
    expect(deriveGps(telemetry, null, now).positionType).toBe('ACTUAL')
    expect(deriveGps(telemetry, null, now + 1000, 15, 86400, false).positionType).toBe(
      'ULTIMA_CONOCIDA',
    )
    expect(deriveGps({ ...telemetry, gps_estado: { fix: false } }, null, now).positionType).toBe(
      'ULTIMA_CONOCIDA',
    )
  })
  it('Bridge v3 no suma dos veces la edad del fix', () => {
    const now = Date.now()
    const telemetry = {
      latitud: 21,
      longitud: -101,
      gps_disponible: true,
      gps_estado: { fix: true, recibe_nmea: true, edad_fix_seg: 12 },
      gps_ultima_confirmacion: now - 12000,
      gps_estado_actualizado: now,
    }
    expect(deriveGps(telemetry, null, now).fixAgeSeconds).toBe(12)
    expect(deriveGps(telemetry, null, now + 4000).positionType).toBe('ULTIMA_CONOCIDA')
  })
})
