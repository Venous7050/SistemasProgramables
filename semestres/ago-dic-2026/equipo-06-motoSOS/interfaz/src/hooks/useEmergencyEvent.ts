/*
 * PROYECTO: MotoSOS
 * MATERIA: Sistemas Programables
 * INTEGRANTES:
 * Alan Mauricio Martínez Coronado — 23240005
 * Emmanuel Alejandro García Silva — 23240007
 * Cristobal Guerrero Fernandez — 23240014
 * OBJETIVO: Consultar y sincronizar el estado de use Emergency Event en React.
 */
import { useAuth } from '@/features/auth/AuthContext'
import { useRealtimeResource } from '@/hooks/useRealtimeResource'
import { emergencyEventSchema } from '@/types/domain'
export function useEmergencyEvent(id?: string) {
  const { can } = useAuth()
  const base = useRealtimeResource('events', { id, enabled: Boolean(id) })
  const gps = useRealtimeResource('eventLocations', {
    id,
    enabled: Boolean(id) && can('ver_ubicacion'),
  })
  const ai = useRealtimeResource('analysis', { id, enabled: Boolean(id) && can('ver_ia') })
  const photo = useRealtimeResource('photos', { id, enabled: Boolean(id) && can('ver_camara') })
  const raw = base.value
    ? {
        ...(base.value as object),
        ...((gps.value as object) ?? {}),
        ...((ai.value as object) ?? {}),
        ...((photo.value as object) ?? {}),
        id,
      }
    : null
  const parsed = raw ? emergencyEventSchema.safeParse(raw) : null
  return {
    event: parsed?.success ? parsed.data : null,
    archival: id ? base.historyMeta?.archivados?.[id] : undefined,
    loading: base.loading || gps.loading || ai.loading || photo.loading,
    error:
      base.error ||
      (parsed && !parsed.success ? 'El evento no tiene una estructura válida.' : null),
    status: base.status,
    retry: () => {
      base.retry()
      gps.retry()
      ai.retry()
      photo.retry()
    },
    supplementErrors: [gps.error, ai.error, photo.error].filter(Boolean),
  }
}
