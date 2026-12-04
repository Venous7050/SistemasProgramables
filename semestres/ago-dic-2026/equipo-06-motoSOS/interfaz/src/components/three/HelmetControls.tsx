/*
 * PROYECTO: MotoSOS
 * MATERIA: Sistemas Programables
 * INTEGRANTES:
 * Alan Mauricio Martínez Coronado — 23240005
 * Emmanuel Alejandro García Silva — 23240007
 * Cristobal Guerrero Fernandez — 23240014
 * OBJETIVO: Presentar y gestionar el componente de interfaz Helmet Controls.
 */
import { Box, Eye, Pause, Play, RotateCcw } from 'lucide-react'

import type { HelmetView } from './helmetTypes'

type HelmetControlsProps = {
  view: HelmetView
  autoRotate: boolean
  reducedMotion: boolean
  onViewChange: (view: HelmetView) => void
  onAutoRotateChange: (enabled: boolean) => void
  onReset: () => void
}

export function HelmetControls({
  view,
  autoRotate,
  reducedMotion,
  onViewChange,
  onAutoRotateChange,
  onReset,
}: HelmetControlsProps) {
  const controlClass = (active = false) =>
    `inline-flex min-h-9 items-center gap-2 rounded-xl border px-3 py-2 text-xs font-bold transition-colors ${
      active
        ? 'border-[color:var(--cyan)] bg-[var(--cyan-soft)] text-[var(--cyan)]'
        : 'border-[var(--line)] bg-[color:color-mix(in_srgb,var(--surface)_88%,transparent)] text-[var(--muted)] hover:text-[var(--text)]'
    }`

  return (
    <div className="flex flex-wrap items-center justify-between gap-2 border-b border-[var(--line)] bg-[color:color-mix(in_srgb,var(--surface)_88%,transparent)] px-3 py-3 sm:px-4">
      <div className="flex flex-wrap gap-2" role="group" aria-label="Vista del casco">
        <button
          type="button"
          className={controlClass(view === 'exterior')}
          aria-pressed={view === 'exterior'}
          onClick={() => onViewChange('exterior')}
        >
          <Box size={15} aria-hidden="true" />
          Exterior
        </button>
        <button
          type="button"
          className={controlClass(view === 'interior')}
          aria-pressed={view === 'interior'}
          onClick={() => onViewChange('interior')}
        >
          <Eye size={15} aria-hidden="true" />
          Interior
        </button>
      </div>
      <div className="flex gap-2">
        {!reducedMotion && (
          <button
            type="button"
            className={controlClass(autoRotate)}
            aria-pressed={autoRotate}
            aria-label={autoRotate ? 'Pausar rotación' : 'Activar rotación'}
            onClick={() => onAutoRotateChange(!autoRotate)}
            title={autoRotate ? 'Pausar rotación' : 'Activar rotación'}
          >
            {autoRotate ? (
              <Pause size={15} aria-hidden="true" />
            ) : (
              <Play size={15} aria-hidden="true" />
            )}
            <span className="hidden sm:inline">Rotación</span>
          </button>
        )}
        <button
          type="button"
          className={controlClass()}
          onClick={onReset}
          title="Restablecer vista"
          aria-label="Restablecer vista"
        >
          <RotateCcw size={15} aria-hidden="true" />
          <span className="hidden sm:inline">Restablecer</span>
        </button>
      </div>
    </div>
  )
}
