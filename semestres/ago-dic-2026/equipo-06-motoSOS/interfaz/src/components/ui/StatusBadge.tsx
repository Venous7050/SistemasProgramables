/*
 * PROYECTO: MotoSOS
 * MATERIA: Sistemas Programables
 * INTEGRANTES:
 * Alan Mauricio Martínez Coronado — 23240005
 * Emmanuel Alejandro García Silva — 23240007
 * Cristobal Guerrero Fernandez — 23240014
 * OBJETIVO: Presentar y gestionar el componente de interfaz Status Badge.
 */
import type { EmergencyState } from '@/types/domain'
import { MapPin, TriangleAlert, type LucideIcon } from 'lucide-react'
import { formatLabel } from '@/utils/formatters'

export type Tone = 'ok' | 'info' | 'warning' | 'critical' | 'neutral'

export function StatusBadge({
  label,
  tone = 'neutral',
  icon,
  pulse = false,
}: {
  label: string
  tone?: Tone
  icon?: LucideIcon
  pulse?: boolean
}) {
  const Icon =
    icon ??
    (/EMERGENCIA_CONFIRMADA|EMERGENCIA_REAL/.test(label)
      ? TriangleAlert
      : /GPS_ACTUAL|ULTIMA_CONOCIDA/.test(label)
        ? MapPin
        : undefined)
  return (
    <span
      className={`status-badge status-${tone} ${Icon ? 'has-icon' : ''} ${pulse || label === 'GPS_ACTUAL' ? 'is-pulsing' : ''}`}
    >
      {Icon && <Icon size={13} aria-hidden="true" />}
      {formatLabel(label)}
    </span>
  )
}

export function emergencyTone(state: EmergencyState): Tone {
  if (state === 'NORMAL') return 'ok'
  if (state === 'ALERTA_PENDIENTE') return 'warning'
  if (state === 'EMERGENCIA_CONFIRMADA') return 'critical'
  if (state === 'FALSA_ALARMA') return 'info'
  return 'neutral'
}
