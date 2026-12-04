/*
 * PROYECTO: MotoSOS
 * MATERIA: Sistemas Programables
 * INTEGRANTES:
 * Alan Mauricio Martínez Coronado — 23240005
 * Emmanuel Alejandro García Silva — 23240007
 * Cristobal Guerrero Fernandez — 23240014
 * OBJETIVO: Consultar y sincronizar el estado de use Realtime Resource en React.
 */
import { useCallback, useEffect, useState } from 'react'
import {
  endBefore,
  limitToLast,
  onValue,
  orderByChild,
  query,
  ref,
  type Query,
} from 'firebase/database'
import { useAuth } from '@/features/auth/AuthContext'
import { useOnlineStatus } from '@/hooks/useOnlineStatus'
import { getFirebaseServices, isFirebaseConfigured } from '@/services/firebase/config'
import { resourceError, type ResourceStatus } from '@/types/resource'
import type { Permission } from '../../shared/contracts'
import { subscribeRealtimePages } from '@/services/realtimePages'

export interface HistoryMetadata {
  inicio_real?: number
  archivados?: Record<
    string,
    { estado?: string; clasificacion?: string; tipo_original?: string; lote?: string }
  >
}

export type Resource =
  | 'telemetry'
  | 'gps'
  | 'lastLocation'
  | 'events'
  | 'analysis'
  | 'photos'
  | 'lastPhoto'
  | 'eventLocations'
  | 'activeIncidents'
export interface Cursor {
  timestamp: number | null
  key: string
}
const resources: Record<Resource, { permission: Permission; view: string; legacy?: string }> = {
  telemetry: { permission: 'ver_telemetria', view: 'telemetria', legacy: 'telemetria_actual' },
  gps: { permission: 'ver_ubicacion', view: 'gps', legacy: 'telemetria_actual' },
  lastLocation: {
    permission: 'ver_ubicacion',
    view: 'ultima_ubicacion',
    legacy: 'ubicacion_ultima_valida',
  },
  events: { permission: 'ver_emergencias', view: 'emergencias', legacy: 'historico_accidentes' },
  analysis: { permission: 'ver_ia', view: 'analisis', legacy: 'historico_accidentes' },
  photos: { permission: 'ver_camara', view: 'fotografias', legacy: 'historico_accidentes' },
  lastPhoto: { permission: 'ver_camara', view: 'ultima_fotografia' },
  eventLocations: {
    permission: 'ver_ubicacion',
    view: 'ubicaciones_eventos',
    legacy: 'historico_accidentes',
  },
  activeIncidents: {
    permission: 'ver_emergencias',
    view: 'incidentes_activos',
    legacy: 'historico_accidentes',
  },
}
export function useRealtimeResource(
  resource: Resource,
  options: {
    id?: string
    limit?: number
    cursor?: Cursor | null
    enabled?: boolean
    pageCount?: number
  } = {},
) {
  const { user, claims, can } = useAuth(),
    online = useOnlineStatus()
  const allowed = can(resources[resource].permission),
    uid = user?.uid,
    admin = claims.admin
  const { id, limit, cursor, enabled = true, pageCount } = options
  const [value, setValue] = useState<unknown>(null),
    [nodes, setNodes] = useState<{ key: string; value: unknown }[]>([])
  const [status, setStatus] = useState<ResourceStatus>('loading'),
    [error, setError] = useState<string | null>(null),
    [attempt, setAttempt] = useState(0)
  const [historyMeta, setHistoryMeta] = useState<HistoryMetadata | null>(null)
  const [hasMore, setHasMore] = useState(false)
  useEffect(() => {
    setValue(null)
    setNodes([])
    setError(null)
    setHistoryMeta(null)
    setHasMore(false)
    if (!enabled) {
      setStatus('empty')
      return
    }
    if (!allowed || !uid) {
      setStatus('forbidden')
      setError('Tu sesión no tiene permiso para consultar este recurso.')
      return
    }
    if (!online) {
      setStatus('offline')
      setError('Sin conexión. No hay una lectura nueva de este recurso.')
      return
    }
    if (!isFirebaseConfigured) {
      setStatus('error')
      setError('La conexión del panel no está configurada.')
      return
    }
    if (id && !/^[\w-]{1,128}$/.test(id)) {
      setStatus('error')
      setError('El identificador no es válido.')
      return
    }
    setStatus('loading')
    const { database } = getFirebaseServices()
    let stopData: (() => void) | undefined,
      currentPath: string | undefined,
      disposed = false,
      failed = false
    const failure = (cause: Error) => {
      if (disposed) return
      failed = true
      const result = resourceError(cause)
      setStatus(result.status)
      setError(result.message)
    }
    const consume = (ready: boolean) => {
      if (disposed) return
      const config = resources[resource]
      const legacy =
        admin && !ready && import.meta.env.VITE_DATA_MODE !== 'projections' && config.legacy
      if (!ready && !legacy) {
        setStatus('error')
        setError('Las lecturas autorizadas aún requieren preparar el backend y su migración.')
        return
      }
      const path = `moto_sos/${legacy ? config.legacy : `vistas/${config.view}`}${id ? `/${id}` : ''}`
      if (currentPath === path) return
      currentPath = path
      stopData?.()
      if (pageCount && limit) {
        const pageSize = Math.min(99, limit - 1)
        stopData = subscribeRealtimePages({
          pageSize,
          pageCount,
          subscribe: (boundary, consumePage) =>
            onValue(
              query(
                ref(database, path),
                orderByChild('timestamp'),
                ...(boundary ? [endBefore(boundary.timestamp, boundary.key)] : []),
                limitToLast(pageSize + 1),
              ),
              (snapshot) => {
                if (disposed) return
                const next: { key: string; value: unknown }[] = []
                snapshot.forEach((child) => {
                  next.push({ key: child.key!, value: child.val() })
                })
                consumePage(next)
              },
              failure,
            ),
          publish: (result) => {
            if (disposed || failed) return
            setNodes(result.nodes)
            setHasMore(result.more)
            setError(null)
            setStatus(result.loading ? 'loading' : result.nodes.length ? 'ready' : 'empty')
          },
        })
        return
      }
      let target: Query = ref(database, path)
      if (limit) {
        target = query(
          target,
          orderByChild('timestamp'),
          ...(cursor ? [endBefore(cursor.timestamp, cursor.key)] : []),
          limitToLast(Math.min(100, limit)),
        )
      }
      stopData = onValue(
        target,
        (snapshot) => {
          if (disposed) return
          const next: { key: string; value: unknown }[] = []
          if (limit)
            snapshot.forEach((child) => {
              next.push({ key: child.key!, value: child.val() })
            })
          setNodes(next)
          setValue(snapshot.val())
          setError(null)
          setStatus(snapshot.exists() ? 'ready' : 'empty')
        },
        failure,
      )
    }
    const stopMeta = onValue(
      ref(database, 'moto_sos/vistas/meta'),
      (meta) => {
        const metadata = meta.child('historial_operativo').val()
        setHistoryMeta(metadata && typeof metadata === 'object' ? metadata : null)
        consume(meta.child('completa').val() === true)
      },
      (cause) => {
        // Old deployed rules know only the legacy contract. Compatibility is
        // limited to a currently verified administrator; readers never fall back.
        if (admin && import.meta.env.VITE_DATA_MODE !== 'projections') consume(false)
        else failure(cause)
      },
    )
    return () => {
      disposed = true
      stopData?.()
      stopMeta()
    }
  }, [resource, id, limit, cursor, enabled, pageCount, allowed, uid, admin, online, attempt])
  return {
    value,
    nodes,
    status,
    historyMeta,
    hasMore,
    error,
    loading: status === 'loading',
    retry: useCallback(() => setAttempt((value) => value + 1), []),
  }
}
