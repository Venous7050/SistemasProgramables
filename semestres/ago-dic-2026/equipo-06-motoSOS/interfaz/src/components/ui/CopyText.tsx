/*
 * PROYECTO: MotoSOS
 * MATERIA: Sistemas Programables
 * INTEGRANTES:
 * Alan Mauricio Martínez Coronado — 23240005
 * Emmanuel Alejandro García Silva — 23240007
 * Cristobal Guerrero Fernandez — 23240014
 * OBJETIVO: Presentar y gestionar el componente de interfaz Copy Text.
 */
import { Check, Copy } from 'lucide-react'
import { useEffect, useRef, useState } from 'react'

export function CopyText({
  value,
  label = 'Copiar',
  compact = false,
}: {
  value: string
  label?: string
  compact?: boolean
}) {
  const [copied, setCopied] = useState(false)
  const [failed, setFailed] = useState(false)
  const timer = useRef<ReturnType<typeof setTimeout> | undefined>(undefined)
  useEffect(() => () => clearTimeout(timer.current), [])
  async function copy() {
    try {
      await navigator.clipboard.writeText(value)
      setCopied(true)
      setFailed(false)
      clearTimeout(timer.current)
      timer.current = setTimeout(() => setCopied(false), 1800)
    } catch {
      setFailed(true)
    }
  }
  return (
    <button
      type="button"
      className={`copy-button ${compact ? 'copy-button-compact' : ''}`}
      onClick={() => void copy()}
      aria-label={copied ? 'Copiado' : label}
      title={failed ? `Copia manualmente: ${value}` : copied ? 'Copiado' : label}
    >
      {copied ? <Check size={13} aria-hidden="true" /> : <Copy size={13} aria-hidden="true" />}
      {!compact && <span>{failed ? 'Selecciona para copiar' : copied ? 'Copiado' : label}</span>}
      {compact && (
        <span className="sr-only" aria-live="polite">
          {copied ? 'Copiado' : ''}
        </span>
      )}
    </button>
  )
}
