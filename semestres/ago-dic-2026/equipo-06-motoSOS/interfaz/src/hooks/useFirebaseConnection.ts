/*
 * PROYECTO: MotoSOS
 * MATERIA: Sistemas Programables
 * INTEGRANTES:
 * Alan Mauricio Martínez Coronado — 23240005
 * Emmanuel Alejandro García Silva — 23240007
 * Cristobal Guerrero Fernandez — 23240014
 * OBJETIVO: Consultar y sincronizar el estado de use Firebase Connection en React.
 */
import { onValue, ref } from 'firebase/database'
import { useEffect, useState } from 'react'
import { getFirebaseServices, isFirebaseConfigured } from '@/services/firebase/config'
export function useFirebaseConnection() {
  const [connected, setConnected] = useState(false)
  useEffect(() => {
    if (!isFirebaseConfigured) return
    return onValue(
      ref(getFirebaseServices().database, '.info/connected'),
      (snapshot) => setConnected(snapshot.val() === true),
      () => setConnected(false),
    )
  }, [])
  return connected
}
