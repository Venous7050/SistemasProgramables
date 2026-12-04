/*
 * PROYECTO: MotoSOS
 * MATERIA: Sistemas Programables
 * INTEGRANTES:
 * Alan Mauricio Martínez Coronado — 23240005
 * Emmanuel Alejandro García Silva — 23240007
 * Cristobal Guerrero Fernandez — 23240014
 * OBJETIVO: Presentar y gestionar el componente de interfaz Helmet Fallback.
 */
import { ShieldAlert } from 'lucide-react'

import { emergencyTone, StatusBadge } from '@/components/ui/StatusBadge'
import type { EmergencyState } from '@/types/domain'

import { HELMET_STATE_VISUALS } from './helmetTypes'

export function HelmetFallback({
  state,
  message = 'Vista 3D no disponible en este dispositivo',
  onRetry,
}: {
  state: EmergencyState
  message?: string
  onRetry?: () => void
}) {
  const visual = HELMET_STATE_VISUALS[state]

  return (
    <div className="flex h-[360px] flex-col items-center justify-center gap-4 bg-[radial-gradient(circle_at_50%_38%,#172531_0%,#080d13_64%)] p-6 text-center sm:h-[430px]">
      <div className="relative flex h-32 w-36 items-center justify-center rounded-t-[52%] rounded-b-[34%] border border-white/10 bg-gradient-to-br from-[#303b48] to-[#111820] shadow-2xl">
        <div className="absolute top-9 right-3 left-3 h-9 rounded-full border border-white/10 bg-[#0a1119]/86" />
        <div className="absolute top-4 left-1/2 h-6 w-7 -translate-x-1/2 rounded border border-white/20 bg-stone-300/80" />
        <ShieldAlert
          size={30}
          className="absolute right-0 bottom-4 left-0 mx-auto"
          style={{ color: visual.accent }}
          aria-hidden="true"
        />
        <span className="absolute right-1/2 bottom-2 h-1.5 w-12 translate-x-1/2 rounded-full bg-red-500/70" />
      </div>
      <StatusBadge label={state} tone={emergencyTone(state)} />
      <p className="max-w-sm text-sm text-slate-300" role="status">
        {message}. La telemetría y los avisos de seguridad siguen disponibles fuera del visor.
      </p>
      {onRetry && (
        <button
          type="button"
          onClick={onRetry}
          className="button border border-white/30 bg-white/10 text-white"
        >
          Reintentar vista 3D
        </button>
      )}
    </div>
  )
}
