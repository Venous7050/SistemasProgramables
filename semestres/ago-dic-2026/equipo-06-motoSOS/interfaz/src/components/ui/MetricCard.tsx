/*
 * PROYECTO: MotoSOS
 * MATERIA: Sistemas Programables
 * INTEGRANTES:
 * Alan Mauricio Martínez Coronado — 23240005
 * Emmanuel Alejandro García Silva — 23240007
 * Cristobal Guerrero Fernandez — 23240014
 * OBJETIVO: Presentar y gestionar el componente de interfaz Metric Card.
 */
import type { LucideIcon } from 'lucide-react'
import type { ReactNode } from 'react'
import { formatLabel, isEmptyMetric, splitMetricValue } from '@/utils/formatters'

import { Card } from './Card'

export function MetricCard({
  label,
  value,
  note,
  icon: Icon,
  tone = 'info',
  action,
}: {
  label: string
  value: string
  note: string
  icon: LucideIcon
  tone?: 'info' | 'ok' | 'warning' | 'critical' | 'neutral'
  action?: ReactNode
}) {
  const display = formatLabel(value)
  const empty = isEmptyMetric(display)
  const metric = splitMetricValue(display)
  return (
    <Card className="metric-card">
      <div className="flex items-start justify-between gap-3">
        <span className="muted text-sm font-semibold">{label}</span>
        <span className={`status-${tone}`}>
          <Icon size={19} aria-hidden="true" />
        </span>
      </div>
      <div>
        <div className={`metric-value ${empty ? 'metric-value-empty' : ''}`}>
          {metric ? (
            <>
              <span>{metric.number}</span> <span className="metric-unit">{metric.unit}</span>
            </>
          ) : (
            display
          )}
        </div>
        <div className="muted mt-2 text-xs leading-5">{formatLabel(note)}</div>
        {action && <div className="mt-2">{action}</div>}
      </div>
    </Card>
  )
}
