/*
 * PROYECTO: MotoSOS
 * MATERIA: Sistemas Programables
 * INTEGRANTES:
 * Alan Mauricio Martínez Coronado — 23240005
 * Emmanuel Alejandro García Silva — 23240007
 * Cristobal Guerrero Fernandez — 23240014
 * OBJETIVO: Consultar y sincronizar el estado de use Evidence Object Url en React.
 */
import { useEffect, useState } from 'react'
import { useAuth } from '@/features/auth/AuthContext'
import { privateEvidence } from '@/services/admin'
import { resourceError, type ResourceStatus } from '@/types/resource'
export function useEvidenceObjectUrl(eventId?: string, enabled = true) {
  const { can, user } = useAuth(),
    allowed = can('ver_camara')
  const [url, setUrl] = useState<string | null>(null),
    [status, setStatus] = useState<ResourceStatus>('empty'),
    [error, setError] = useState<string | null>(null)
  useEffect(() => {
    setUrl(null)
    setError(null)
    if (!enabled || !eventId) {
      setStatus('empty')
      return
    }
    if (!allowed) {
      setStatus('forbidden')
      setError('Tu sesión no tiene permiso para fotografías.')
      return
    }
    const controller = new AbortController(),
      timer = setTimeout(() => controller.abort(), 10000)
    let objectUrl: string | null = null,
      active = true
    setStatus('loading')
    privateEvidence(eventId, controller.signal)
      .then((blob) => {
        if (!active) return
        objectUrl = URL.createObjectURL(blob)
        setUrl(objectUrl)
        setStatus('ready')
      })
      .catch((cause) => {
        if (active) {
          setUrl(null)
          const result = resourceError(cause)
          setStatus(result.status)
          setError(cause instanceof Error ? cause.message : result.message)
        }
      })
      .finally(() => clearTimeout(timer))
    return () => {
      active = false
      clearTimeout(timer)
      controller.abort()
      if (objectUrl) URL.revokeObjectURL(objectUrl)
    }
  }, [eventId, enabled, allowed, user?.uid])
  return { url, loading: status === 'loading', error, status }
}
