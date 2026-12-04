/*
 * PROYECTO: MotoSOS
 * MATERIA: Sistemas Programables
 * INTEGRANTES:
 * Alan Mauricio Martínez Coronado — 23240005
 * Emmanuel Alejandro García Silva — 23240007
 * Cristobal Guerrero Fernandez — 23240014
 * OBJETIVO: Presentar y gestionar el componente de interfaz Toggle Switch.
 */
import { LoaderCircle } from 'lucide-react'

export function ToggleSwitch({
  checked,
  disabled,
  busy = false,
  label,
  onChange,
}: {
  checked: boolean
  disabled?: boolean
  busy?: boolean
  label: string
  onChange: (next: boolean) => void
}) {
  return (
    <button
      type="button"
      role="switch"
      aria-checked={checked}
      aria-label={label}
      aria-busy={busy}
      disabled={disabled}
      className={`toggle-switch ${checked ? 'is-on' : ''}`}
      onClick={() => onChange(!checked)}
    >
      <span className="toggle-thumb">
        {busy && <LoaderCircle size={14} className="animate-spin" aria-hidden="true" />}
      </span>
    </button>
  )
}
