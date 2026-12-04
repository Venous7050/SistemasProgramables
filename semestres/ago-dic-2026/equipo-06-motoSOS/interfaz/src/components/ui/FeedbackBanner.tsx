/*
 * PROYECTO: MotoSOS
 * MATERIA: Sistemas Programables
 * INTEGRANTES:
 * Alan Mauricio Martínez Coronado — 23240005
 * Emmanuel Alejandro García Silva — 23240007
 * Cristobal Guerrero Fernandez — 23240014
 * OBJETIVO: Presentar y gestionar el componente de interfaz Feedback Banner.
 */
import { CircleAlert, RefreshCw } from 'lucide-react'
import { friendlyError } from '@/utils/formatters'

export function FeedbackBanner({
  message,
  onRetry,
  context = 'general',
}: {
  message: string
  onRetry?: () => void
  context?: 'accounts' | 'general'
}) {
  return (
    <div role="alert" className="feedback-banner">
      <CircleAlert size={19} className="shrink-0" aria-hidden="true" />
      <p className="min-w-0 flex-1 text-sm leading-6">{friendlyError(message, context)}</p>
      {onRetry && (
        <button
          type="button"
          className="button button-secondary !min-h-9 !px-3 !py-1.5 !text-xs"
          onClick={onRetry}
        >
          <RefreshCw size={14} aria-hidden="true" /> Reintentar
        </button>
      )}
    </div>
  )
}
