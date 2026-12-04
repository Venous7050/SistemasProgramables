/*
 * PROYECTO: MotoSOS
 * MATERIA: Sistemas Programables
 * INTEGRANTES:
 * Alan Mauricio Martínez Coronado — 23240005
 * Emmanuel Alejandro García Silva — 23240007
 * Cristobal Guerrero Fernandez — 23240014
 * OBJETIVO: Implementar el servicio local web lifecycle del gateway web.
 */
import { access } from 'node:fs/promises'

// El BAT de detencion solicita cerrar solo este Vite, sin terminar otros Node.
export function installWebLifecycle(server) {
  if (!process.env.MOTOSOS_STOP_FILE) return
  let closing = false
  const timer = setInterval(async () => {
    if (closing) return
    try {
      await access(process.env.MOTOSOS_STOP_FILE)
    } catch {
      return
    }
    closing = true
    clearInterval(timer)
    await server.close()
    process.exitCode = 0
  }, 500)
  timer.unref()
  server.httpServer?.once('close', () => clearInterval(timer))
}
