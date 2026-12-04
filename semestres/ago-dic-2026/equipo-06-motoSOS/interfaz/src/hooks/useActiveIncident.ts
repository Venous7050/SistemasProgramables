/*
 * PROYECTO: MotoSOS
 * MATERIA: Sistemas Programables
 * INTEGRANTES:
 * Alan Mauricio Martínez Coronado — 23240005
 * Emmanuel Alejandro García Silva — 23240007
 * Cristobal Guerrero Fernandez — 23240014
 * OBJETIVO: Consultar y sincronizar el estado de use Active Incident en React.
 */
import { useRealtimeResource } from '@/hooks/useRealtimeResource'
import { emergencyEventSchema } from '@/types/domain'
export function useActiveIncident() {
  const source = useRealtimeResource('activeIncidents', { limit: 50 })
  const events = source.nodes.flatMap((child) => {
    const parsed = emergencyEventSchema.safeParse({ id: child.key, ...(child.value as object) })
    return parsed.success ? [parsed.data] : []
  })
  const event =
    events
      .filter(
        (event) =>
          event.tipo === 'EMERGENCIA_CONFIRMADA' && event.resolucion?.estado !== 'RESUELTA',
      )
      .sort((a, b) => (b.timestamp ?? 0) - (a.timestamp ?? 0))[0] ?? null
  return { event, error: source.error, status: source.status, retry: source.retry }
}
