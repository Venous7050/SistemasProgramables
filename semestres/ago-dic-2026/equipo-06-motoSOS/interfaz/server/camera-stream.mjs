/*
 * PROYECTO: MotoSOS
 * MATERIA: Sistemas Programables
 * INTEGRANTES:
 * Alan Mauricio Martínez Coronado — 23240005
 * Emmanuel Alejandro García Silva — 23240007
 * Cristobal Guerrero Fernandez — 23240014
 * OBJETIVO: Implementar el servicio local camera stream del gateway web.
 */
// Bounded authenticated NDJSON stream. A slow client skips frames instead of queuing them.
export async function serveCameraStream({
  response,
  session,
  readFrame,
  reauthorize,
  maxDurationMs = 20000,
  fps = 12,
}) {
  let closed = false
  const controller = new AbortController()
  const close = () => {
    closed = true
    controller.abort()
  }
  response.once('close', close)
  response.writeHead(200, {
    'Content-Type': 'application/x-ndjson; charset=utf-8',
    'Cache-Control': 'private, no-store, no-transform',
    'X-Content-Type-Options': 'nosniff',
    'X-Accel-Buffering': 'no',
  })
  response.flushHeaders?.()
  const started = performance.now()
  let lastSequence,
    lastCapture,
    lastAnalysis,
    lastSent = -Infinity,
    nextAuth = started + 5000
  const delay = (ms) =>
    new Promise((resolve) => {
      const done = () => {
        clearTimeout(timer)
        controller.signal.removeEventListener('abort', done)
        resolve()
      }
      const timer = setTimeout(done, ms)
      controller.signal.addEventListener('abort', done, { once: true })
      if (controller.signal.aborted) done()
    })
  const drain = () =>
    new Promise((resolve) => {
      const done = () => {
        clearTimeout(timer)
        response.off('drain', done)
        response.off('close', done)
        resolve()
      }
      const timer = setTimeout(() => {
        close()
        response.destroy()
        done()
      }, 2000)
      response.once('drain', done)
      response.once('close', done)
      if (response.destroyed) done()
    })
  try {
    while (!closed && performance.now() - started < maxDurationMs) {
      const iteration = performance.now()
      if (session.expires < Date.now()) break
      if (iteration >= nextAuth) {
        try {
          await reauthorize()
        } catch {
          response.write(
            JSON.stringify({
              error: {
                code: 'permission-denied',
                message: 'La sesión ya no tiene acceso a la cámara.',
              },
            }) + '\n',
          )
          break
        }
        nextAuth = performance.now() + 5000
      }
      if (closed) break
      session.expires = Date.now() + 20000
      const frame = await readFrame()
      if (closed) break
      const newFrame =
        frame.connected &&
        frame.jpeg &&
        (frame.sequence !== lastSequence || frame.captureId !== lastCapture)
      if (newFrame || iteration - lastSent >= 1000) {
        const payload = { ...frame, sentAt: Date.now() }
        if (!newFrame) payload.jpeg = null
        if (frame.analysisSequence === lastAnalysis && frame.captureId === lastCapture)
          delete payload.analysisJpeg
        if (newFrame) lastSequence = frame.sequence
        lastCapture = frame.captureId
        lastAnalysis = frame.analysisSequence
        lastSent = iteration
        if (!response.write(JSON.stringify(payload) + '\n')) await drain()
      }
      await delay(Math.max(1, 1000 / fps - (performance.now() - iteration)))
    }
  } finally {
    close()
    response.off('close', close)
    if (!response.destroyed && !response.writableEnded) response.end()
  }
}
