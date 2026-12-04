/*
 * PROYECTO: MotoSOS
 * MATERIA: Sistemas Programables
 * INTEGRANTES:
 * Alan Mauricio Martínez Coronado — 23240005
 * Emmanuel Alejandro García Silva — 23240007
 * Cristobal Guerrero Fernandez — 23240014
 * OBJETIVO: Presentar y gestionar el componente de interfaz Map Panel.
 */
import { lazy, Suspense } from 'react'

import { Card } from '@/components/ui/Card'
import { EmptyState } from '@/components/ui/EmptyState'

const DeviceMap = lazy(() => import('./DeviceMap'))

export function MapPanel({
  position,
  label,
}: {
  position: { lat: number; lng: number } | null
  label: string
}) {
  if (!position) {
    return (
      <Card>
        <EmptyState
          title="Sin posición disponible"
          message="El GPS no ha reportado coordenadas válidas. No se mostrará una ubicación predeterminada."
        />
      </Card>
    )
  }
  return (
    <Card className="overflow-hidden">
      <Suspense fallback={<div className="skeleton h-[420px] rounded-none" />}>
        <DeviceMap lat={position.lat} lng={position.lng} label={label} />
      </Suspense>
    </Card>
  )
}
