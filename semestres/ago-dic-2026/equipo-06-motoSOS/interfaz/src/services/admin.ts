/*
 * PROYECTO: MotoSOS
 * MATERIA: Sistemas Programables
 * INTEGRANTES:
 * Alan Mauricio Martínez Coronado — 23240005
 * Emmanuel Alejandro García Silva — 23240007
 * Cristobal Guerrero Fernandez — 23240014
 * OBJETIVO: Implementar la integración de datos admin de la interfaz.
 */
import { httpsCallable } from 'firebase/functions'
import { getFirebaseServices } from '@/services/firebase/config'
import { resolveBackendUrl } from '@/services/backendUrl'
import type { AccessInput, BackendStatus, UserInput, UserPage } from '../../shared/contracts'

function serverUrl() {
  return resolveBackendUrl(
    import.meta.env.VITE_ADMIN_API_URL || import.meta.env.VITE_CAMERA_GATEWAY_URL,
    window.location.origin,
    import.meta.env.DEV || import.meta.env.VITE_USE_EMULATORS === 'true',
  )
}
export class BackendError extends Error {
  constructor(
    public code: string,
    message: string,
  ) {
    super(message)
  }
}
export async function adminCall<T>(name: string, data: unknown = {}): Promise<T> {
  const services = getFirebaseServices(),
    base = serverUrl()
  if (!services.auth.currentUser) throw new BackendError('unauthenticated', 'Debes iniciar sesión.')
  if (!base) {
    const response = await httpsCallable<unknown, T>(services.functions, name, { timeout: 10000 })(
      data,
    )
    return response.data
  }
  const controller = new AbortController(),
    timer = setTimeout(() => controller.abort(), 10000)
  try {
    const token = await services.auth.currentUser.getIdToken()
    const response = await fetch(`${base}/api/${name}`, {
      method: 'POST',
      headers: { Authorization: `Bearer ${token}`, 'Content-Type': 'application/json' },
      body: JSON.stringify(data),
      cache: 'no-store',
      signal: controller.signal,
    })
    const result = (await response.json()) as { data: T; error?: { code: string; message: string } }
    if (!response.ok || result.error)
      throw new BackendError(
        result.error?.code ?? 'unavailable',
        result.error?.message ?? 'El servidor no está disponible.',
      )
    return result.data
  } finally {
    clearTimeout(timer)
  }
}
export const adminService = {
  status: () => adminCall<BackendStatus>('getServiceStatus'),
  list: (pageToken?: string) =>
    adminCall<UserPage>('listUsers', { pageSize: 50, ...(pageToken ? { pageToken } : {}) }),
  create: (input: UserInput) =>
    adminCall<{ uid: string; activationLink?: string; operationId: string }>('createUser', input),
  update: (input: AccessInput) =>
    adminCall<{ ok: boolean; operationId: string }>('updateUserAccess', input),
  reset: (uid: string) => adminCall<{ resetLink: string }>('generateUserResetLink', { uid }),
  profile: (name: string, operationId: string) =>
    adminCall<{ ok: boolean }>('updateOwnProfile', { name, operationId }),
  resume: (operationId: string) => adminCall<unknown>('resumeAdminOperation', { operationId }),
  resolve: (eventId: string, operationId: string) =>
    adminCall<{ ok: boolean }>('resolveEmergency', { eventId, operationId }),
}
export async function privateEvidence(eventId: string, signal: AbortSignal) {
  const services = getFirebaseServices(),
    user = services.auth.currentUser
  if (!user) throw new BackendError('unauthenticated', 'Debes iniciar sesión.')
  const base = serverUrl()
  const url = base
    ? `${base}/evidence/${encodeURIComponent(eventId)}`
    : `https://${import.meta.env.VITE_FIREBASE_FUNCTIONS_REGION || 'us-central1'}-${services.app.options.projectId}.cloudfunctions.net/evidence?eventId=${encodeURIComponent(eventId)}`
  const token = await user.getIdToken()
  const response = await fetch(url, {
    headers: { Authorization: `Bearer ${token}` },
    cache: 'no-store',
    signal,
  })
  if (!response.ok)
    throw new BackendError(
      response.status === 403
        ? 'permission-denied'
        : response.status === 404
          ? 'not-found'
          : 'unavailable',
      'La fotografía no está disponible o tu sesión no tiene permiso vigente.',
    )
  if (!response.headers.get('Content-Type')?.startsWith('image/jpeg'))
    throw new BackendError('invalid-argument', 'La respuesta no es una fotografía válida.')
  const blob = await response.blob()
  if (blob.size > 12 * 1024 * 1024)
    throw new BackendError('invalid-argument', 'La fotografía supera el tamaño permitido.')
  return blob
}
