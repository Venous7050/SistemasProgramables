/*
 * PROYECTO: MotoSOS
 * MATERIA: Sistemas Programables
 * INTEGRANTES:
 * Alan Mauricio Martínez Coronado — 23240005
 * Emmanuel Alejandro García Silva — 23240007
 * Cristobal Guerrero Fernandez — 23240014
 * OBJETIVO: Presentar y gestionar el componente de interfaz Helmet Visualization.
 */
import { Component, lazy, memo, Suspense, useMemo, useState, type ReactNode } from 'react'
import type { EmergencyState } from '@/types/domain'
import { HelmetFallback } from './HelmetFallback'
import type { HelmetComponentStatuses } from './helmetTypes'
const HelmetScene = lazy(() => import('./HelmetScene'))
export function supportsWebGL2() {
  try {
    const canvas = document.createElement('canvas'),
      context = canvas.getContext('webgl2')
    if (!context) return false
    context.getExtension('WEBGL_lose_context')?.loseContext()
    return true
  } catch {
    return false
  }
}
class HelmetBoundary extends Component<
  { children: ReactNode; fallback: ReactNode },
  { failed: boolean }
> {
  state = { failed: false }
  static getDerivedStateFromError() {
    return { failed: true }
  }
  render() {
    return this.state.failed ? this.props.fallback : this.props.children
  }
}
export const HelmetVisualization = memo(function HelmetVisualization({
  state,
  statuses,
  stale,
}: {
  state: EmergencyState
  statuses?: HelmetComponentStatuses
  stale?: boolean
}) {
  const [attempt, setAttempt] = useState(0)
  const supported = useMemo(() => {
    void attempt
    return supportsWebGL2()
  }, [attempt])
  const retry = () => setAttempt((value) => value + 1)
  const fallback = <HelmetFallback state={state} onRetry={retry} />
  if (!supported) return fallback
  return (
    <HelmetBoundary key={attempt} fallback={fallback}>
      <Suspense fallback={<HelmetFallback state={state} message="Cargando vista 3D" />}>
        <HelmetScene state={state} statuses={statuses} stale={stale} onRecover={retry} />
      </Suspense>
    </HelmetBoundary>
  )
})
