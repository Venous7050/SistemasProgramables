/*
 * PROYECTO: MotoSOS
 * MATERIA: Sistemas Programables
 * INTEGRANTES:
 * Alan Mauricio Martínez Coronado — 23240005
 * Emmanuel Alejandro García Silva — 23240007
 * Cristobal Guerrero Fernandez — 23240014
 * OBJETIVO: Implementar telemetry State en Interfaz\src\utils.
 */
import type { EmergencyState, Telemetry } from '@/types/domain'

export const FUTURE_TOLERANCE_MS = 5000
export function ageSeconds(timestamp: number | undefined, now = Date.now()) {
  return timestamp === undefined ||
    !Number.isFinite(timestamp) ||
    timestamp > now + FUTURE_TOLERANCE_MS
    ? null
    : Math.max(0, (now - timestamp) / 1000)
}
export function safetyState(telemetry: Telemetry | null): EmergencyState {
  if (
    telemetry?.emergencia_confirmada === true ||
    telemetry?.estado_alerta === 'EMERGENCIA_CONFIRMADA' ||
    telemetry?.estado_emergencia === 'CONFIRMADA' ||
    telemetry?.estado_emergencia === 'NOTIFICADA'
  )
    return 'EMERGENCIA_CONFIRMADA'
  switch (telemetry?.estado_alerta) {
    case 'NORMAL':
    case 'ALERTA_PENDIENTE':
    case 'FALSA_ALARMA':
      return telemetry.estado_alerta
  }
  switch (telemetry?.estado_emergencia) {
    case 'IMPACTO_DETECTADO':
    case 'PREALERTA':
      return 'ALERTA_PENDIENTE'
    case 'CANCELADA':
      return 'FALSA_ALARMA'
    case 'NORMAL':
      return 'NORMAL'
    default:
      return 'DESCONOCIDO'
  }
}
export function deriveEmergencyState(telemetry: Telemetry | null, stale: boolean): EmergencyState {
  const safety = safetyState(telemetry)
  return safety === 'EMERGENCIA_CONFIRMADA' ? safety : stale ? 'DESCONECTADO' : safety
}
export function connectivity(age: number | null, staleSeconds: number) {
  return age === null || age > Math.max(60, staleSeconds * 4)
    ? 'DESCONECTADO'
    : age > staleSeconds
      ? 'SIN_TELEMETRIA_RECIENTE'
      : 'EN_LINEA'
}
export type GpsClassification =
  | 'POSICION_ACTUAL'
  | 'ULTIMA_POSICION_CONOCIDA'
  | 'POSICION_CADUCADA'
  | 'SIN_FIX'
  | 'SIN_NMEA'
  | 'SIN_DATOS'
export interface LastLocation {
  latitud: number
  longitud: number
  timestamp: number
  calidad?: string
}
export function deriveGps(
  telemetry: Telemetry | null,
  last: LastLocation | null,
  now = Date.now(),
  fixSeconds = 15,
  historicalSeconds = 86400,
  communicationAvailable = true,
) {
  const fixAge = ageSeconds(telemetry?.gps_ultima_confirmacion, now)
  const moduleAge = telemetry?.gps_estado?.edad_fix_seg
  // Bridge v3 descuenta la edad del modulo al guardar gps_ultima_confirmacion.
  // El contrato anterior guardaba fecha de recepcion y requiere sumar esa edad.
  const moduleAgeValid =
    typeof moduleAge === 'number' && Number.isFinite(moduleAge) && moduleAge >= 0
  const age =
    fixAge === null
      ? null
      : fixAge +
        (telemetry?.gps_estado_actualizado !== undefined ? 0 : moduleAgeValid ? moduleAge : 0)
  const point =
    telemetry?.latitud !== undefined && telemetry.longitud !== undefined
      ? { lat: telemetry.latitud, lng: telemetry.longitud }
      : null
  const current =
    communicationAvailable &&
    point &&
    telemetry?.gps_disponible === true &&
    telemetry.gps_estado?.fix === true &&
    telemetry.gps_estado?.recibe_nmea !== false &&
    age !== null &&
    age <= fixSeconds
  if (current)
    return {
      position: point,
      positionType: 'ACTUAL' as const,
      classification: 'POSICION_ACTUAL' as GpsClassification,
      positionTimestamp: telemetry!.gps_ultima_confirmacion!,
      fixAgeSeconds: age,
    }
  const old =
    last ??
    (point && telemetry?.gps_ultima_confirmacion
      ? { latitud: point.lat, longitud: point.lng, timestamp: telemetry.gps_ultima_confirmacion }
      : null)
  if (old) {
    const historicalAge = ageSeconds(old.timestamp, now)
    const expired = historicalAge === null || historicalAge > historicalSeconds
    return {
      position: { lat: old.latitud, lng: old.longitud },
      positionType: expired ? ('CADUCADA' as const) : ('ULTIMA_CONOCIDA' as const),
      classification: expired
        ? ('POSICION_CADUCADA' as GpsClassification)
        : ('ULTIMA_POSICION_CONOCIDA' as GpsClassification),
      positionTimestamp: old.timestamp,
      fixAgeSeconds: historicalAge,
    }
  }
  return {
    position: null,
    positionType: 'SIN_POSICION' as const,
    classification: (telemetry?.gps_estado?.estado === 'SIN_NMEA'
      ? 'SIN_NMEA'
      : telemetry?.gps_estado
        ? 'SIN_FIX'
        : 'SIN_DATOS') as GpsClassification,
    positionTimestamp: null,
    fixAgeSeconds: null,
  }
}
