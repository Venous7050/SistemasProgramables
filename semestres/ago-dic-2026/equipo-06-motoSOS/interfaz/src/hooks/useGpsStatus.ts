/*
 * PROYECTO: MotoSOS
 * MATERIA: Sistemas Programables
 * INTEGRANTES:
 * Alan Mauricio Martínez Coronado — 23240005
 * Emmanuel Alejandro García Silva — 23240007
 * Cristobal Guerrero Fernandez — 23240014
 * OBJETIVO: Consultar y sincronizar el estado de use Gps Status en React.
 */
import { useEffect, useState } from 'react'
import { onValue, ref } from 'firebase/database'
import { z } from 'zod'
import { useRealtimeResource } from '@/hooks/useRealtimeResource'
import { useFirebaseConnection } from '@/hooks/useFirebaseConnection'
import { latitudeSchema, longitudeSchema, timestampSchema, telemetrySchema } from '@/types/domain'
import { ageSeconds, deriveGps, type LastLocation } from '@/utils/telemetryState'
import { getFirebaseServices, isFirebaseConfigured } from '@/services/firebase/config'
import { useAuth } from '@/features/auth/AuthContext'
const lastSchema = z.object({
  latitud: latitudeSchema,
  longitud: longitudeSchema,
  timestamp: timestampSchema,
  calidad: z.string().optional(),
})
const configured = Number(import.meta.env.VITE_GPS_FIX_SECONDS || 15),
  historical = Number(import.meta.env.VITE_GPS_HISTORY_SECONDS || 86400)
export function useGpsStatus() {
  const { user, can } = useAuth()
  const uid = user?.uid
  const allowed = can('ver_ubicacion') || can('ver_telemetria')
  const source = useRealtimeResource('gps'),
    lastSource = useRealtimeResource('lastLocation'),
    firebaseConnected = useFirebaseConnection()
  const [now, setNow] = useState(Date.now())
  const [bridge, setBridge] = useState<{
    estado?: string
    ultimo_latido?: number
    version?: number
  } | null>(null)
  const [bridgeError, setBridgeError] = useState<string | null>(null)
  useEffect(() => {
    setBridge(null)
    setBridgeError(null)
    if (!uid || !allowed || !isFirebaseConfigured) return
    const timer = setInterval(() => setNow(Date.now()), 1000)
    const stopBridge = onValue(
      ref(getFirebaseServices().database, 'moto_sos/configuracion/telemetry_bridge'),
      (snapshot) => {
        setBridge(snapshot.val())
        setBridgeError(null)
      },
      () => {
        setBridge(null)
        setBridgeError('No se pudo consultar el estado del Bridge.')
      },
    )
    return () => {
      clearInterval(timer)
      stopBridge()
    }
  }, [uid, allowed])
  const telemetryParsed = source.value ? telemetrySchema.safeParse(source.value) : null
  const telemetry = telemetryParsed?.success ? telemetryParsed.data : null
  const parsed = lastSource.value ? lastSchema.safeParse(lastSource.value) : null
  const value = parsed?.success ? parsed.data : null
  const last =
    value?.latitud !== undefined && value.longitud !== undefined && value.timestamp !== undefined
      ? (value as LastLocation)
      : null
  const bridgeAge = ageSeconds(bridge?.ultimo_latido, now)
  const telemetryAge = ageSeconds(telemetry?.ultima_actualizacion, now)
  const bridgeFresh =
    firebaseConnected && bridgeAge !== null && bridgeAge <= 16 && bridge?.estado === 'CONECTADO'
  const esp32Fresh = telemetryAge !== null && telemetryAge <= 10
  const gps = deriveGps(
    telemetry,
    last,
    now,
    Number.isFinite(configured) ? Math.max(1, configured) : 15,
    Number.isFinite(historical) ? Math.max(60, historical) : 86400,
    firebaseConnected && esp32Fresh,
  )
  const connectionState = !firebaseConnected
    ? 'FIREBASE_DESCONECTADO'
    : !bridgeFresh
      ? 'BRIDGE_DESCONECTADO'
      : !esp32Fresh
        ? 'ESP32_DESCONECTADO'
        : 'CONECTADO'
  return {
    ...gps,
    gpsState: esp32Fresh && firebaseConnected ? telemetry?.gps_estado : undefined,
    telemetry,
    firebaseConnected,
    bridge,
    bridgeError,
    bridgeFresh,
    esp32Fresh,
    connectionState,
    stale: gps.classification !== 'POSICION_ACTUAL',
    loading: source.loading || lastSource.loading,
    error: source.error || lastSource.error,
    status: source.status,
    retry: () => {
      source.retry()
      lastSource.retry()
    },
  }
}
