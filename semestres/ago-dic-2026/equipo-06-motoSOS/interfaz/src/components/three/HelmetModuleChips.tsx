/*
 * PROYECTO: MotoSOS
 * MATERIA: Sistemas Programables
 * INTEGRANTES:
 * Alan Mauricio Martínez Coronado — 23240005
 * Emmanuel Alejandro García Silva — 23240007
 * Cristobal Guerrero Fernandez — 23240014
 * OBJETIVO: Presentar y gestionar el componente de interfaz Helmet Module Chips.
 */
import type { EmergencyState } from '@/types/domain'
import { formatLabel } from '@/utils/formatters'
import {
  HELMET_COMPONENTS,
  type HelmetComponentId,
  type HelmetComponentStatuses,
} from './helmetTypes'

function chipState(value: string | undefined, disconnected: boolean) {
  if (!value) return { tone: 'neutral', text: '', detail: 'Sin estado disponible' }
  const text = value.replace(' reportados', '')
  if (disconnected || /sin telemetría/i.test(value))
    return {
      tone: 'neutral',
      text: /telemetría/i.test(value) ? 'Sin conexión' : text,
      detail: 'Último dato recibido; sin telemetría reciente',
    }
  if (/sin señal/i.test(value)) return { tone: 'warning', text: 'Buscando señal', detail: text }
  if (/sin lectura/i.test(value)) return { tone: 'neutral', text: 'Sin lectura', detail: text }
  if (/vigente|disponible/i.test(value)) return { tone: 'ok', text: 'En línea', detail: text }
  return { tone: 'info', text: formatLabel(text), detail: text }
}

export function HelmetModuleChips({
  state,
  statuses,
  selected,
  onSelect,
  stale,
}: {
  state: EmergencyState
  statuses: HelmetComponentStatuses
  selected: HelmetComponentId | null
  onSelect: (id: HelmetComponentId) => void
  stale?: boolean
}) {
  return (
    <div className="border-t border-[var(--line)] bg-[var(--surface)] px-4 py-3">
      <p className="muted mb-2 text-[10px] font-semibold tracking-wide uppercase">
        Módulos integrados
      </p>
      <div className="flex flex-wrap gap-2" role="group" aria-label="Componentes del casco">
        {HELMET_COMPONENTS.map((component) => {
          const status = chipState(
            statuses[component.id],
            stale || state === 'DESCONECTADO' || state === 'DESCONOCIDO',
          )
          return (
            <button
              key={component.id}
              type="button"
              className="module-chip"
              aria-pressed={selected === component.id}
              title={`${component.name}: ${status.detail}`}
              onClick={() => onSelect(component.id)}
            >
              <span className={`state-dot is-${status.tone}`} aria-hidden="true" />
              <span>{component.shortName}</span>
              {status.text && <span className="module-chip-value">· {status.text}</span>}
            </button>
          )
        })}
      </div>
    </div>
  )
}
