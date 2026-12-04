/*
 * PROYECTO: MotoSOS
 * MATERIA: Sistemas Programables
 * INTEGRANTES:
 * Alan Mauricio Martínez Coronado — 23240005
 * Emmanuel Alejandro García Silva — 23240007
 * Cristobal Guerrero Fernandez — 23240014
 * OBJETIVO: Implementar retention en el backend Firebase Functions.
 */
import { record } from './ports.js'
const day = 86400000
export function terminalCommandExpired(value: unknown, now = Date.now(), days = 7) {
  const data = record(value)
  return (
    ['PUBLICADO_MQTT', 'ERROR', 'RECHAZADO', 'EXPIRADO'].includes(String(data.estado)) &&
    typeof data.timestamp === 'number' &&
    Number.isFinite(data.timestamp) &&
    data.timestamp < now - days * day &&
    typeof data.expira_en === 'number' &&
    data.expira_en < now
  )
}
export const proposedRetention = {
  commandDays: 7,
  auditDays: 180,
  photoDays: 365,
  approved: false,
} as const
