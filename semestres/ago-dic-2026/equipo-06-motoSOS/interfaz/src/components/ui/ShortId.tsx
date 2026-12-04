/*
 * PROYECTO: MotoSOS
 * MATERIA: Sistemas Programables
 * INTEGRANTES:
 * Alan Mauricio Martínez Coronado — 23240005
 * Emmanuel Alejandro García Silva — 23240007
 * Cristobal Guerrero Fernandez — 23240014
 * OBJETIVO: Presentar y gestionar el componente de interfaz Short Id.
 */
import { CopyText } from './CopyText'

export function ShortId({ id, copyable = true }: { id: string; copyable?: boolean }) {
  return (
    <span className="short-id" title={id}>
      <code>#{id.slice(-6)}</code>
      {copyable && <CopyText value={id} label="Copiar identificador completo" compact />}
    </span>
  )
}
