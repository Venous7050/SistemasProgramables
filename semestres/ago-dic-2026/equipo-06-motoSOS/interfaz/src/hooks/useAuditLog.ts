/*
 * PROYECTO: MotoSOS
 * MATERIA: Sistemas Programables
 * INTEGRANTES:
 * Alan Mauricio Martínez Coronado — 23240005
 * Emmanuel Alejandro García Silva — 23240007
 * Cristobal Guerrero Fernandez — 23240014
 * OBJETIVO: Consultar y sincronizar el estado de use Audit Log en React.
 */
import { useEffect, useState } from 'react'
import { limitToLast, onValue, orderByChild, query, ref } from 'firebase/database'

import { getFirebaseServices, isFirebaseConfigured } from '@/services/firebase/config'
import type { AuditEntry } from '@/types/domain'

export function useAuditLog(limit = 100) {
  const [entries, setEntries] = useState<AuditEntry[]>([])
  const [loading, setLoading] = useState(isFirebaseConfigured)
  const [error, setError] = useState<string | null>(null)

  useEffect(() => {
    if (!isFirebaseConfigured) {
      setLoading(false)
      return
    }
    const auditQuery = query(
      ref(getFirebaseServices().database, 'moto_sos/auditoria'),
      orderByChild('timestamp'),
      limitToLast(limit),
    )
    return onValue(
      auditQuery,
      (snapshot) => {
        const next: AuditEntry[] = []
        snapshot.forEach((child) => {
          next.push({ id: child.key!, ...child.val() })
        })
        next.sort((a, b) => (b.timestamp || 0) - (a.timestamp || 0))
        setEntries(next)
        setLoading(false)
      },
      (listenerError) => {
        setError(listenerError.message)
        setLoading(false)
      },
    )
  }, [limit])

  return { entries, loading, error }
}
