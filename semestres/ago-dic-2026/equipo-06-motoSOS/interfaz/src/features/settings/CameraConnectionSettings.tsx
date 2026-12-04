/*
 * PROYECTO: MotoSOS
 * MATERIA: Sistemas Programables
 * INTEGRANTES:
 * Alan Mauricio Martínez Coronado — 23240005
 * Emmanuel Alejandro García Silva — 23240007
 * Cristobal Guerrero Fernandez — 23240014
 * OBJETIVO: Presentar y gestionar el componente de interfaz Camera Connection Settings.
 */
import { useCallback, useEffect, useState } from 'react'
import { useAuth } from '@/features/auth/AuthContext'
import { getFirebaseServices } from '@/services/firebase/config'
import { resolveCameraBase } from '@/hooks/useCameraCapabilities'
import { Card } from '@/components/ui/Card'
import { Button } from '@/components/ui/Button'

export function CameraConnectionSettings() {
  const { claims, user } = useAuth()
  const [origin, setOrigin] = useState('')
  const [allowed, setAllowed] = useState<string[]>([])
  const [busy, setBusy] = useState(false)
  const [message, setMessage] = useState<string | null>(null)
  const [error, setError] = useState<string | null>(null)
  const request = useCallback(async (method: string, body?: unknown, signal?: AbortSignal) => {
    const base = resolveCameraBase(import.meta.env.VITE_CAMERA_GATEWAY_URL || 'same-origin')
    const current = getFirebaseServices().auth.currentUser
    if (!base || !current) throw new Error('El gateway o la sesión no están disponibles.')
    const response = await fetch(new URL('v1/config', base), {
      method,
      headers: {
        Authorization: `Bearer ${await current.getIdToken()}`,
        'Content-Type': 'application/json',
      },
      ...(body ? { body: JSON.stringify(body) } : {}),
      cache: 'no-store',
      signal,
    })
    const result = await response.json()
    if (!response.ok) throw new Error(result.error?.message || 'No se pudo configurar la cámara.')
    return result
  }, [])
  useEffect(() => {
    if (!claims.admin || !user?.uid) return
    const controller = new AbortController()
    void request('GET', undefined, controller.signal)
      .then((result) => {
        if (!controller.signal.aborted) {
          setOrigin(result.origin)
          setAllowed(result.allowedHosts)
        }
      })
      .catch((cause) => {
        if (!controller.signal.aborted) setError(cause.message)
      })
    return () => controller.abort()
  }, [claims.admin, user?.uid, request])
  if (!claims.admin) return null
  return (
    <Card className="card-pad lg:col-span-2">
      <h2 className="text-xl font-semibold">Conexión de IP Webcam</h2>
      <p className="muted mt-2 text-sm">
        La dirección se comprueba desde el Bridge antes de guardarla. El teléfono debe tener IP
        Webcam iniciado.
      </p>
      <form
        className="mt-4 flex flex-col gap-3"
        onSubmit={(event) => {
          event.preventDefault()
          setBusy(true)
          setError(null)
          setMessage(null)
          void request('PUT', { origin }, AbortSignal.timeout(25000))
            .then((result) => {
              setOrigin(result.origin)
              setMessage(
                result.snapshot
                  ? 'Dirección guardada. Fotografía de la cámara verificada.'
                  : 'Dirección guardada. Video verificado; se usará como respaldo para las fotografías.',
              )
            })
            .catch((cause) => setError(cause.message))
            .finally(() => setBusy(false))
        }}
      >
        <label className="text-sm font-semibold" htmlFor="camera-origin">
          Dirección y puerto de la cámara
        </label>
        <input
          id="camera-origin"
          className="input"
          value={origin}
          maxLength={200}
          disabled={busy}
          required
          onChange={(event) => setOrigin(event.target.value)}
          placeholder="http://IP_DEL_TELEFONO:8080"
        />
        <p className="muted text-xs">
          Destinos autorizados: {allowed.join(', ') || 'Ninguno configurado'}. Las nuevas IP deben
          autorizarse en la configuración local del servidor.
        </p>
        <div>
          <Button type="submit" disabled={busy || !origin}>
            {busy ? 'Comprobando cámara…' : 'Comprobar y guardar dirección'}
          </Button>
        </div>
        {error && (
          <p role="alert" className="text-sm text-[var(--red)]">
            {error}
          </p>
        )}
        {message && (
          <p role="status" className="text-sm text-[var(--green)]">
            {message}
          </p>
        )}
      </form>
    </Card>
  )
}
