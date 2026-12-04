/*
 * PROYECTO: MotoSOS
 * MATERIA: Sistemas Programables
 * INTEGRANTES:
 * Alan Mauricio Martínez Coronado — 23240005
 * Emmanuel Alejandro García Silva — 23240007
 * Cristobal Guerrero Fernandez — 23240014
 * OBJETIVO: Consultar y sincronizar el estado de use Camera Capabilities en React.
 */
import { useCallback, useEffect, useRef, useState } from 'react'
import { getFirebaseServices } from '@/services/firebase/config'
import { readCameraStream } from '@/services/cameraStream'

export type CameraState =
  'unconfigured' | 'unavailable' | 'forbidden' | 'disconnected' | 'paused' | 'image' | 'streaming'
export type ManualCaptureResult = {
  id: string
  timestamp: number
  fecha_hora_local: string
  size?: number
  ruta?: string
  analysis?: {
    estado?: string
    objetos?: { descripcion?: string; confianza?: number }[]
    placas_candidatas?: { texto?: string; confianza_ocr?: number }[]
  }
}
export type CameraAnalysis = {
  camera?: string
  connected?: boolean
  yolo?: string
  yoloEnabled?: boolean
  analysisFps?: number
  sourceFps?: number
  sourceIntervalMs?: number
  sequence?: number
  captureId?: string
  sentAt?: number
  frameAgeMs?: number
  analysisSequence?: number
  analysisFinishedAt?: number
  inferenceMs?: number
  analysisAgeMs?: number
  analysisFresh?: boolean
  objectCount?: number
  frameAt?: number
  analysisAt?: number
  lastDetectionAt?: number
  error?: string | null
  objects?: { clase: string; descripcion: string; confianza: number; bbox: number[] }[]
}
type CameraFrame = CameraAnalysis & { jpeg?: string | null; analysisJpeg?: string | null }
export type RenderedFrame = {
  sequence: number
  frameAt: number
  displayedAt: number
  intervalMs: number | null
}

export function resolveCameraBase(configured = 'same-origin'): URL | null {
  try {
    const base = new URL(
      configured === 'same-origin' ? '/camera/' : configured,
      window.location.origin,
    )
    const loopback = ['127.0.0.1', 'localhost', '[::1]'].includes(base.hostname)
    if (
      (base.protocol !== 'https:' && !(base.protocol === 'http:' && loopback)) ||
      base.username ||
      base.password ||
      base.search ||
      base.hash
    )
      return null
    if (!base.pathname.endsWith('/')) base.pathname += '/'
    return base
  } catch {
    return null
  }
}

export function useCameraCapabilities(enabled = true) {
  const [state, setState] = useState<CameraState>('paused')
  const [checkedAt, setCheckedAt] = useState<number | null>(null)
  const [lastFrameAt, setLastFrameAt] = useState<number | null>(null)
  const [loading, setLoading] = useState(false)
  const [attempt, setAttempt] = useState(0)
  const [paused, setPaused] = useState(true)
  const [image, setImage] = useState<string | null>(null)
  const [analysisImage, setAnalysisImage] = useState<string | null>(null)
  const [frameIdentity, setFrameIdentity] = useState<{ sequence: number; frameAt: number } | null>(
    null,
  )
  const [videoFps, setVideoFps] = useState<number | null>(null)
  const [frameIntervalMs, setFrameIntervalMs] = useState<number | null>(null)
  const [frameSamples, setFrameSamples] = useState<RenderedFrame[]>([])
  const rendered = useRef<{ sequence: number; monotonic: number }[]>([])
  const [analysis, setAnalysis] = useState<CameraAnalysis | null>(null)
  const [error, setError] = useState<string | null>(null)
  const [capturing, setCapturing] = useState(false)
  const [lastCapture, setLastCapture] = useState<ManualCaptureResult | null>(null)
  const [captureError, setCaptureError] = useState<string | null>(null)

  useEffect(() => {
    let active = true,
      objectUrl: string | undefined,
      analysisUrl: string | undefined,
      sessionId: string | undefined
    let next: ReturnType<typeof setTimeout> | undefined, controller: AbortController | undefined
    let failures = 0,
      authorization: string | undefined
    let transport: string | undefined,
      lastSequence = -1,
      lastAnalysisSequence = -1
    let captureId: string | undefined
    const base = resolveCameraBase(import.meta.env.VITE_CAMERA_GATEWAY_URL || 'same-origin')
    const clearImage = () => {
      if (objectUrl) URL.revokeObjectURL(objectUrl)
      objectUrl = undefined
      if (active) setImage(null)
      if (analysisUrl) URL.revokeObjectURL(analysisUrl)
      analysisUrl = undefined
      if (active) {
        setAnalysisImage(null)
        setVideoFps(null)
        setFrameIntervalMs(null)
        setFrameIdentity(null)
      }
      rendered.current = []
    }
    const release = () => {
      if (sessionId && authorization && base) {
        void fetch(new URL(`v1/sessions/${sessionId}`, base), {
          method: 'DELETE',
          headers: { Authorization: authorization },
          keepalive: true,
          cache: 'no-store',
          signal: AbortSignal.timeout(15000),
        }).catch(() => {})
        sessionId = undefined
      }
    }
    setImage(null)
    setAnalysis(null)
    setAnalysisImage(null)
    setFrameIdentity(null)
    setVideoFps(null)
    setFrameIntervalMs(null)
    setFrameSamples([])
    rendered.current = []
    setError(null)
    setLoading(false)
    if (!enabled) {
      setState('forbidden')
      return
    }
    if (!base) {
      setState('unconfigured')
      return
    }
    if (paused) {
      setState('paused')
      return
    }

    async function request(path: string, method = 'GET') {
      const user = getFirebaseServices().auth.currentUser
      if (!user) throw Object.assign(new Error('Debes iniciar sesión.'), { status: 401 })
      authorization = `Bearer ${await user.getIdToken()}`
      const response = await fetch(new URL(path, base!), {
        method,
        headers: { Authorization: authorization },
        signal: controller?.signal,
        cache: 'no-store',
      })
      if (!response.ok) {
        const data = await response.json()
        throw Object.assign(new Error(data.error?.message || 'El gateway no está disponible.'), {
          status: response.status,
        })
      }
      return response
    }
    const jpegUrl = (jpeg: string) => {
      const decoded = atob(jpeg)
      if (decoded.length > 9_000_000) throw new Error('El fotograma supera el límite permitido.')
      const bytes = Uint8Array.from(decoded, (char) => char.charCodeAt(0))
      return URL.createObjectURL(new Blob([bytes], { type: 'image/jpeg' }))
    }
    const consume = (data: CameraFrame) => {
      if (!active || document.hidden) return
      // Never keep JPEG strings in React metadata or in a growing frame list.
      const { jpeg, analysisJpeg, ...metadata } = data
      if (data.captureId !== captureId) {
        clearImage()
        captureId = data.captureId
        lastSequence = lastAnalysisSequence = -1
      }
      setAnalysis(metadata)
      setCheckedAt(Date.now())
      setLoading(false)
      if (!data.connected) {
        clearImage()
        setState(data.camera === 'CONECTANDO' ? 'streaming' : 'disconnected')
        setError(
          data.error || 'IP Webcam no entrega video. Revisa el servidor del teléfono y la red.',
        )
        failures++
        return
      }
      failures = 0
      if ((data.frameAgeMs ?? 0) > 1000) setVideoFps(0)
      setError(data.error || null)
      if (jpeg && (data.sequence === undefined || data.sequence > lastSequence)) {
        const previous = objectUrl
        objectUrl = jpegUrl(jpeg)
        setImage(objectUrl)
        if (previous) URL.revokeObjectURL(previous)
        if (data.sequence !== undefined && data.frameAt) {
          lastSequence = data.sequence
          setFrameIdentity({ sequence: data.sequence, frameAt: data.frameAt })
        }
        setLastFrameAt(data.frameAt ?? null)
        setState('image')
      }
      if (data.analysisFresh === false) {
        if (analysisUrl) URL.revokeObjectURL(analysisUrl)
        analysisUrl = undefined
        setAnalysisImage(null)
        lastAnalysisSequence = -1
      } else if (analysisJpeg && data.analysisSequence !== lastAnalysisSequence) {
        const previous = analysisUrl
        analysisUrl = jpegUrl(analysisJpeg)
        lastAnalysisSequence = data.analysisSequence ?? -1
        setAnalysisImage(analysisUrl)
        if (previous) URL.revokeObjectURL(previous)
      }
    }
    const hidden = () => {
      if (document.hidden) {
        controller?.abort()
        clearImage()
        release()
        setAnalysis(null)
      }
    }
    document.addEventListener('visibilitychange', hidden)
    async function poll() {
      if (!active) return
      if (document.hidden) {
        clearImage()
        release()
        setAnalysis(null)
        next = setTimeout(poll, 1000)
        return
      }
      controller = new AbortController()
      const timeout = setTimeout(() => controller?.abort(), 15000)
      if (!sessionId) setLoading(true)
      let retry = true
      try {
        if (!sessionId) {
          const session = await (await request('v1/sessions', 'POST')).json()
          sessionId = session.id
          transport = session.streamTransport
          lastSequence = lastAnalysisSequence = -1
          if (!active) {
            release()
            return
          }
        }
        if (transport === 'ndjson') {
          // The server ends each stream after 20 s to refresh the token/session.
          clearTimeout(timeout)
          let watchdog: ReturnType<typeof setTimeout>
          const arm = () => {
            clearTimeout(watchdog)
            watchdog = setTimeout(() => controller?.abort(), 10000)
          }
          arm()
          try {
            const response = await request(`v1/sessions/${sessionId}/stream`)
            await readCameraStream<CameraFrame>(response, (frame) => {
              arm()
              consume(frame)
            })
          } finally {
            clearTimeout(watchdog!)
          }
        } else {
          // Compatibility with the gateway already running; no 250 ms artificial pause.
          consume(await (await request(`v1/sessions/${sessionId}/frame`)).json())
        }
      } catch (cause) {
        if (active && !document.hidden) {
          clearImage()
          setAnalysis(null)
          const status = (cause as { status?: number }).status
          if (status === 401 || status === 403) {
            setState('forbidden')
            retry = false
            release()
          } else {
            setState('unavailable')
            if (status === 404) sessionId = undefined
            setError(cause instanceof Error ? cause.message : 'El gateway de cámara no respondió.')
            failures++
          }
        }
      } finally {
        clearTimeout(timeout)
        if (active) {
          setCheckedAt(Date.now())
          setLoading(false)
          if (retry)
            next = setTimeout(
              poll,
              document.hidden ? 1000 : failures ? Math.min(5000, 500 * 2 ** failures) : 16,
            )
        }
      }
    }
    void poll()
    return () => {
      active = false
      clearTimeout(next)
      controller?.abort()
      document.removeEventListener('visibilitychange', hidden)
      clearImage()
      release()
    }
  }, [attempt, enabled, paused])

  const frameRendered = useCallback((sequence: number, frameAt: number) => {
    if (!Number.isSafeInteger(sequence) || !frameAt) return
    const times = rendered.current
    if (times.length && sequence <= times[times.length - 1].sequence) return
    const now = performance.now()
    const interval = times.length ? now - times[times.length - 1].monotonic : null
    times.push({ sequence, monotonic: now })
    while (times.length && now - times[0].monotonic > 3000) times.shift()
    const duration = now - times[0].monotonic
    setVideoFps(times.length > 1 && duration > 0 ? ((times.length - 1) * 1000) / duration : null)
    setFrameIntervalMs(interval)
    setFrameSamples((samples) => [
      ...samples.slice(-2),
      { sequence, frameAt, displayedAt: Date.now(), intervalMs: interval },
    ])
  }, [])

  const capturePhoto = useCallback(async () => {
    if (capturing) return null
    setCapturing(true)
    setCaptureError(null)
    try {
      const base = resolveCameraBase(import.meta.env.VITE_CAMERA_GATEWAY_URL || 'same-origin')
      if (!base) throw new Error('El gateway requiere HTTPS o acceso local por localhost.')
      const user = getFirebaseServices().auth.currentUser
      if (!user) throw new Error('Debes iniciar sesión para capturar una fotografía.')
      const response = await fetch(new URL('v1/capture', base), {
        method: 'POST',
        headers: { Authorization: `Bearer ${await user.getIdToken()}` },
        cache: 'no-store',
        signal: AbortSignal.timeout(125000),
      })
      const payload = await response.json()
      if (!response.ok || !payload.id)
        throw new Error(
          payload.error?.message || 'No se pudo capturar la fotografía. Verifica IP Webcam.',
        )
      const captured = payload as ManualCaptureResult
      setLastCapture(captured)
      return captured
    } catch (cause) {
      setCaptureError(cause instanceof Error ? cause.message : 'No se pudo completar la captura.')
      return null
    } finally {
      setCapturing(false)
    }
  }, [capturing])

  return {
    state,
    checkedAt,
    lastFrameAt,
    loading,
    image,
    analysisImage,
    frameIdentity,
    frameRendered,
    videoFps,
    frameIntervalMs,
    frameSamples,
    analysis,
    error,
    livePreview: state === 'image',
    paused,
    capturing,
    lastCapture,
    captureError,
    capturePhoto,
    startViewing: useCallback(() => {
      setPaused(false)
      setAttempt((value) => value + 1)
    }, []),
    stopViewing: useCallback(() => setPaused(true), []),
    retry: useCallback(() => {
      setPaused(false)
      setAttempt((value) => value + 1)
    }, []),
  }
}
