/*
 * PROYECTO: MotoSOS
 * MATERIA: Sistemas Programables
 * INTEGRANTES:
 * Alan Mauricio Martínez Coronado — 23240005
 * Emmanuel Alejandro García Silva — 23240007
 * Cristobal Guerrero Fernandez — 23240014
 * OBJETIVO: Presentar y gestionar el componente de interfaz Dialog.
 */
import { useEffect, useId, useRef, type ReactNode } from 'react'
export function Dialog({
  open,
  title,
  onClose,
  children,
  className = '',
}: {
  open: boolean
  title: string
  onClose: () => void
  children: ReactNode
  className?: string
}) {
  const dialog = useRef<HTMLDialogElement>(null),
    titleId = useId()
  useEffect(() => {
    const element = dialog.current
    if (!element) return
    const previous = document.activeElement as HTMLElement | null
    if (open) {
      if (element.showModal) element.showModal()
      else element.setAttribute('open', '')
    } else if (element.open) element.close?.()
    return () => {
      if (element.open) element.close?.()
      if (open) previous?.focus()
    }
  }, [open])
  return (
    <dialog
      ref={dialog}
      aria-labelledby={titleId}
      className={`app-dialog ${className}`}
      onCancel={onClose}
      onClose={onClose}
    >
      <h2 id={titleId} className="mb-4 text-lg font-semibold">
        {title}
      </h2>
      {children}
    </dialog>
  )
}
