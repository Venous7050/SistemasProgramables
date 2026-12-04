/*
 * PROYECTO: MotoSOS
 * MATERIA: Sistemas Programables
 * INTEGRANTES:
 * Alan Mauricio Martínez Coronado — 23240005
 * Emmanuel Alejandro García Silva — 23240007
 * Cristobal Guerrero Fernandez — 23240014
 * OBJETIVO: Implementar la integración de datos camera Stream de la interfaz.
 */
// A bounded reader: when several frames arrive together, display only the newest.
export async function readCameraStream<T>(response: Response, consume: (frame: T) => void) {
  if (!response.body) throw new Error('El gateway no entregó un flujo de video.')
  const reader = response.body.getReader()
  const decoder = new TextDecoder()
  let buffer = ''
  try {
    while (true) {
      const { done, value } = await reader.read()
      if (done) break
      buffer += decoder.decode(value, { stream: true })
      if (buffer.length > 32_000_000) throw new Error('El fotograma supera el límite permitido.')
      let newline, latest: T | undefined
      while ((newline = buffer.indexOf('\n')) !== -1) {
        const line = buffer.slice(0, newline)
        buffer = buffer.slice(newline + 1)
        if (line) {
          const frame = JSON.parse(line)
          if (frame.error?.code === 'permission-denied')
            throw Object.assign(new Error(frame.error.message), { status: 403 })
          latest = frame as T
        }
      }
      if (latest) consume(latest)
    }
    if (buffer.trim()) throw new Error('El flujo terminó con un fotograma incompleto.')
  } finally {
    await reader.cancel().catch(() => {})
    reader.releaseLock()
  }
}
