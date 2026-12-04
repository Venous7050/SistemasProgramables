/*
 * PROYECTO: MotoSOS
 * MATERIA: Sistemas Programables
 * INTEGRANTES:
 * Alan Mauricio Martínez Coronado — 23240005
 * Emmanuel Alejandro García Silva — 23240007
 * Cristobal Guerrero Fernandez — 23240014
 * OBJETIVO: Presentar y gestionar el componente de interfaz Empty State.
 */
import { CircleSlash2 } from 'lucide-react'
import type { ReactNode } from 'react'
import { friendlyError } from '@/utils/formatters'

export function EmptyState({
  title,
  message,
  action,
}: {
  title: string
  message: string
  action?: ReactNode
}) {
  return (
    <div className="flex min-h-48 flex-col items-center justify-center gap-3 p-6 text-center">
      <span className="rounded-2xl bg-[var(--surface-2)] p-3 text-[var(--muted)]">
        <CircleSlash2 aria-hidden="true" />
      </span>
      <div>
        <h2 className="font-bold">{title}</h2>
        <p className="muted mt-1 max-w-lg text-sm leading-6">{friendlyError(message)}</p>
      </div>
      {action}
    </div>
  )
}
