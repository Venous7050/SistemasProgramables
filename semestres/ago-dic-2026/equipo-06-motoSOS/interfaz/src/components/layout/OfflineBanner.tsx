/*
 * PROYECTO: MotoSOS
 * MATERIA: Sistemas Programables
 * INTEGRANTES:
 * Alan Mauricio Martínez Coronado — 23240005
 * Emmanuel Alejandro García Silva — 23240007
 * Cristobal Guerrero Fernandez — 23240014
 * OBJETIVO: Presentar y gestionar el componente de interfaz Offline Banner.
 */
import { WifiOff } from 'lucide-react'

import { useOnlineStatus } from '@/hooks/useOnlineStatus'

export function OfflineBanner() {
  const online = useOnlineStatus()
  if (online) return null
  return (
    <div className="offline-banner" role="alert">
      <WifiOff className="mr-2 inline" size={16} aria-hidden="true" />
      Sin Internet. La interfaz puede abrirse, pero los datos no son lecturas en vivo y los comandos
      están deshabilitados.
    </div>
  )
}
