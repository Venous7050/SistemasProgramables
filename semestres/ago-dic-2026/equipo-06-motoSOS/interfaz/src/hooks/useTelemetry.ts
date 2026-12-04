/*
 * PROYECTO: MotoSOS
 * MATERIA: Sistemas Programables
 * INTEGRANTES:
 * Alan Mauricio Martínez Coronado — 23240005
 * Emmanuel Alejandro García Silva — 23240007
 * Cristobal Guerrero Fernandez — 23240014
 * OBJETIVO: Consultar y sincronizar el estado de use Telemetry en React.
 */
import { useEffect, useState, useMemo } from 'react'
import { useRealtimeResource } from '@/hooks/useRealtimeResource'
import { useFirebaseConnection } from '@/hooks/useFirebaseConnection'
import { telemetrySchema } from '@/types/domain'
import {
  ageSeconds as age,
  connectivity,
  deriveEmergencyState,
  safetyState,
} from '@/utils/telemetryState'
export { deriveEmergencyState } from '@/utils/telemetryState'
const seconds = Number(import.meta.env.VITE_TELEMETRY_STALE_SECONDS || 15)
export const telemetryStaleSeconds = Number.isFinite(seconds) ? Math.max(5, seconds) : 15
export function useTelemetry() {
  const resource = useRealtimeResource('telemetry'),
    firebaseConnected = useFirebaseConnection()
  const [now, setNow] = useState(Date.now())
  useEffect(() => {
    const timer = setInterval(() => setNow(Date.now()), 1000)
    return () => clearInterval(timer)
  }, [])
  const parsed = useMemo(
    () => (resource.value ? telemetrySchema.safeParse(resource.value) : null),
    [resource.value],
  )
  const telemetry = parsed?.success ? parsed.data : null
  const ageSeconds = age(telemetry?.ultima_actualizacion, now),
    stale = ageSeconds === null || ageSeconds > telemetryStaleSeconds
  const deviceAgeSeconds = age(telemetry?.dispositivo_ultima_confirmacion, now)
  const deviceConnected =
    firebaseConnected &&
    telemetry?.dispositivo_estado === 'CONECTADO' &&
    deviceAgeSeconds !== null &&
    deviceAgeSeconds <= telemetryStaleSeconds
  const raw =
    resource.value && typeof resource.value === 'object'
      ? (resource.value as Record<string, unknown>)
      : {}
  const invalidFields = ['fuerza_g', 'temperatura', 'bpm', 'ultima_actualizacion'].filter(
    (key) => raw[key] !== undefined && raw[key] !== null && telemetry?.[key] === undefined,
  )
  return {
    telemetry,
    firebaseConnected,
    loading: resource.loading,
    error:
      resource.error ||
      (parsed && !parsed.success ? 'La estructura de telemetría no es válida.' : null),
    status: resource.status === 'ready' && stale ? ('stale' as const) : resource.status,
    ageSeconds,
    deviceAgeSeconds,
    deviceConnected,
    stale,
    state: deriveEmergencyState(telemetry, stale),
    securityState: safetyState(telemetry),
    connectivity: connectivity(ageSeconds, telemetryStaleSeconds),
    validBpm: telemetry?.bpm && telemetry.bpm > 0 ? telemetry.bpm : undefined,
    invalidFields,
    retry: resource.retry,
  }
}
