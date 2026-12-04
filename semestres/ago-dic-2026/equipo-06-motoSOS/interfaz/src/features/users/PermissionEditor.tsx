/*
 * PROYECTO: MotoSOS
 * MATERIA: Sistemas Programables
 * INTEGRANTES:
 * Alan Mauricio Martínez Coronado — 23240005
 * Emmanuel Alejandro García Silva — 23240007
 * Cristobal Guerrero Fernandez — 23240014
 * OBJETIVO: Presentar y gestionar el componente de interfaz Permission Editor.
 */
import { permissionLabels } from '@/config/permissions'
import type { Permission, Permissions } from '../../../shared/contracts'
export function PermissionEditor({
  value,
  onChange,
  disabled = false,
}: {
  value: Permissions
  onChange: (value: Permissions) => void
  disabled?: boolean
}) {
  return (
    <fieldset disabled={disabled}>
      <legend className="muted mb-2 text-sm">Permisos de acceso</legend>
      <div className="flex flex-wrap gap-2">
        {Object.entries(permissionLabels).map(([key, label]) => (
          <label
            key={key}
            className="flex min-h-11 items-center gap-2 rounded-xl border border-[var(--line)] px-3 text-sm"
          >
            <input
              type="checkbox"
              checked={value[key as Permission]}
              onChange={(event) => onChange({ ...value, [key]: event.target.checked })}
            />
            {label}
          </label>
        ))}
      </div>
    </fieldset>
  )
}
