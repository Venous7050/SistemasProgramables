/*
 * PROYECTO: MotoSOS
 * MATERIA: Sistemas Programables
 * INTEGRANTES:
 * Alan Mauricio Martínez Coronado — 23240005
 * Emmanuel Alejandro García Silva — 23240007
 * Cristobal Guerrero Fernandez — 23240014
 * OBJETIVO: Verificar telemetry mediante pruebas automatizadas.
 */
import { describe, expect, it } from 'vitest'

import { deriveEmergencyState, telemetryStaleSeconds } from '@/hooks/useTelemetry'
import { telemetrySchema } from '@/types/domain'
import { formatValue } from '@/utils/format'

describe('contrato de telemetría', () => {
  it('no convierte BPM cero en una lectura visible válida', () => {
    const parsed = telemetrySchema.parse({ bpm: 0, ultima_actualizacion: Date.now() })
    expect(parsed.bpm).toBe(0)
    expect(parsed.bpm && parsed.bpm > 0 ? parsed.bpm : undefined).toBeUndefined()
  })

  it('marca la telemetría antigua como desconectada aunque el estado guardado sea normal', () => {
    const telemetry = telemetrySchema.parse({ estado_alerta: 'NORMAL', ultima_actualizacion: 1 })
    expect(deriveEmergencyState(telemetry, true)).toBe('DESCONECTADO')
    expect(telemetryStaleSeconds).toBeGreaterThanOrEqual(5)
  })

  it('conserva estados de emergencia conocidos y rechaza valores inventados', () => {
    const emergency = telemetrySchema.parse({ estado_alerta: 'EMERGENCIA_CONFIRMADA' })
    const unknown = telemetrySchema.parse({ estado_alerta: 'OTRO' })
    expect(deriveEmergencyState(emergency, false)).toBe('EMERGENCIA_CONFIRMADA')
    expect(deriveEmergencyState(unknown, false)).toBe('DESCONOCIDO')
  })

  it('muestra datos ausentes explícitamente', () => {
    expect(formatValue(undefined, 'BPM')).toBe('Sin lectura')
    expect(formatValue(Number.NaN, 'G')).toBe('Sin lectura')
  })
})
