/*
 * PROYECTO: MotoSOS
 * MATERIA: Sistemas Programables
 * INTEGRANTES:
 * Alan Mauricio Martínez Coronado — 23240005
 * Emmanuel Alejandro García Silva — 23240007
 * Cristobal Guerrero Fernandez — 23240014
 * OBJETIVO: Consultar y sincronizar el estado de use Emergency History en React.
 */
import { useCallback, useEffect, useMemo, useState } from 'react'
import { useRealtimeResource, type Resource } from '@/hooks/useRealtimeResource'
import { emergencyEventSchema } from '@/types/domain'
import { useAuth } from '@/features/auth/AuthContext'
const MAX_LOADED = 500

export function useEmergencyHistory(
  initialLimit = 25,
  kind: Extract<Resource, 'events' | 'analysis' | 'photos'> = 'events',
) {
  const size = Math.min(50, Math.max(1, initialLimit))
  const auth = useAuth()
  const session = [
    kind,
    auth.user?.uid,
    auth.claims.active,
    ...['ver_emergencias', 'ver_ubicacion', 'ver_ia', 'ver_camara'].map((p) =>
      auth.can(p as 'ver_emergencias'),
    ),
  ].join(':')
  const [window, setWindow] = useState({ session, pages: 1 })
  const pages = window.session === session ? window.pages : 1
  const options = { limit: size + 1, pageCount: pages }
  const source = useRealtimeResource(kind, options)
  const locations = useRealtimeResource('eventLocations', {
    ...options,
    enabled: kind === 'events' && auth.can('ver_ubicacion'),
  })
  const analysis = useRealtimeResource('analysis', {
    ...options,
    enabled: kind === 'events' && auth.can('ver_ia'),
  })
  const photos = useRealtimeResource('photos', {
    ...options,
    enabled: kind === 'events' && auth.can('ver_camara'),
  })
  const loading = source.loading || locations.loading || analysis.loading || photos.loading
  const events = useMemo(() => {
    const supplements = [locations.nodes, analysis.nodes, photos.nodes].map(
      (nodes) => new Map(nodes.map((child) => [child.key, child.value])),
    )
    return source.nodes
      .slice(-MAX_LOADED)
      .flatMap((child) => {
        if (source.historyMeta?.archivados?.[child.key]?.estado === 'ARCHIVADO') return []
        const merged = Object.assign(
          {},
          child.value,
          ...supplements.map((map) => map.get(child.key)),
          { id: child.key },
        )
        const parsed = emergencyEventSchema.safeParse(merged)
        return parsed.success ? [parsed.data] : []
      })
      .sort(
        (a, b) =>
          (b.timestamp ?? 0) - (a.timestamp ?? 0) || (a.id < b.id ? 1 : a.id > b.id ? -1 : 0),
      )
  }, [source.nodes, source.historyMeta, locations.nodes, analysis.nodes, photos.nodes])
  const limitReached = pages * size >= MAX_LOADED
  const mayHaveMore = source.hasMore && !limitReached
  const loadMore = useCallback(() => {
    if (!loading && mayHaveMore) setWindow({ session, pages: pages + 1 })
  }, [loading, mayHaveMore, session, pages])
  // Traverse entirely archived pages without stranding an active older row.
  useEffect(() => {
    if (!loading && events.length === 0 && mayHaveMore) loadMore()
  }, [loading, events.length, mayHaveMore, loadMore])
  const retry = () => {
    source.retry()
    locations.retry()
    analysis.retry()
    photos.retry()
  }
  return {
    events,
    loading,
    error: source.error ?? locations.error ?? analysis.error ?? photos.error,
    status: events.length
      ? source.status
      : loading
        ? 'loading'
        : source.error
          ? source.status
          : 'empty',
    pageSize: size,
    loadMore,
    mayHaveMore,
    loadedCount: events.length,
    limitReached,
    retry,
  }
}
