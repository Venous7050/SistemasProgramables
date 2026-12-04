/*
 * PROYECTO: MotoSOS
 * MATERIA: Sistemas Programables
 * INTEGRANTES:
 * Alan Mauricio Martínez Coronado — 23240005
 * Emmanuel Alejandro García Silva — 23240007
 * Cristobal Guerrero Fernandez — 23240014
 * OBJETIVO: Consultar y sincronizar el estado de use Backend Status en React.
 */
import { useCallback, useEffect, useState } from 'react'
import { useAuth } from '@/features/auth/AuthContext'
import { useOnlineStatus } from '@/hooks/useOnlineStatus'
import { adminService } from '@/services/admin'
import type { BackendStatus } from '../../shared/contracts'

export function useBackendStatus() {
  const { user, claims } = useAuth(),
    online = useOnlineStatus()
  const uid = user?.uid
  const [status, setStatus] = useState<BackendStatus | null>(null),
    [loading, setLoading] = useState(false),
    [error, setError] = useState<string | null>(null),
    [attempt, setAttempt] = useState(0)
  useEffect(() => {
    let active = true
    setStatus(null)
    if (!uid || !claims.active || !online) {
      setLoading(false)
      setError(online ? 'La sesión no tiene acceso vigente.' : 'Sin conexión al servidor.')
      return
    }
    setLoading(true)
    setError(null)
    adminService
      .status()
      .then((value) => {
        if (active) setStatus(value)
      })
      .catch(() => {
        if (active)
          setError(
            'El backend confiable no está disponible. Las operaciones que lo requieren están bloqueadas.',
          )
      })
      .finally(() => {
        if (active) setLoading(false)
      })
    return () => {
      active = false
    }
  }, [uid, claims.active, online, attempt])
  return { status, loading, error, retry: useCallback(() => setAttempt((value) => value + 1), []) }
}
