/*
 * PROYECTO: MotoSOS
 * MATERIA: Sistemas Programables
 * INTEGRANTES:
 * Alan Mauricio Martínez Coronado — 23240005
 * Emmanuel Alejandro García Silva — 23240007
 * Cristobal Guerrero Fernandez — 23240014
 * OBJETIVO: Presentar y gestionar el componente de interfaz Pwa Update Banner.
 */
import { useSyncExternalStore } from 'react'
import { pwaUpdate } from '@/services/pwa'
export function PwaUpdateBanner() {
  const state = useSyncExternalStore(pwaUpdate.subscribe, pwaUpdate.snapshot, pwaUpdate.snapshot)
  if (!state.pending || state.postponed) return null
  return (
    <aside className="pwa-update-banner" role="status" aria-live="polite">
      <div>
        <strong>Nueva versión disponible</strong>
        <p className="muted mt-1 text-sm">Guarda los formularios antes de actualizar.</p>
        {state.error && (
          <p role="alert" className="mt-2 text-sm text-[var(--red)]">
            {state.error}
          </p>
        )}
      </div>
      <div className="flex flex-wrap gap-2">
        <button
          type="button"
          className="button button-secondary"
          onClick={pwaUpdate.postpone}
          disabled={state.applying}
        >
          Posponer
        </button>
        <button
          type="button"
          className="button button-primary"
          onClick={() => void pwaUpdate.apply()}
          disabled={state.applying}
        >
          {state.applying ? 'Actualizando…' : 'Actualizar aplicación'}
        </button>
      </div>
    </aside>
  )
}
