/*
 * PROYECTO: MotoSOS
 * MATERIA: Sistemas Programables
 * INTEGRANTES:
 * Alan Mauricio Martínez Coronado — 23240005
 * Emmanuel Alejandro García Silva — 23240007
 * Cristobal Guerrero Fernandez — 23240014
 * OBJETIVO: Implementar http en el backend Firebase Functions.
 */
import type { MotoSOSService } from './core/service.js'
import { ServiceError, type ActorToken } from './core/ports.js'

export const methods = (service: MotoSOSService) => ({
  getServiceStatus: (token: ActorToken) => service.getServiceStatus(token),
  createUser: (token: ActorToken, data: unknown) => service.createUser(token, data),
  listUsers: (token: ActorToken, data: unknown) => service.listUsers(token, data),
  updateUserAccess: (token: ActorToken, data: unknown) => service.updateUserAccess(token, data),
  generateUserResetLink: (token: ActorToken, data: unknown) =>
    service.generateUserResetLink(token, data),
  updateOwnProfile: (token: ActorToken, data: unknown) => service.updateOwnProfile(token, data),
  sendDeviceCommand: (token: ActorToken, data: unknown) => service.sendDeviceCommand(token, data),
  resumeAdminOperation: (token: ActorToken, data: unknown) =>
    service.resumeAdminOperation(token, data),
  resolveEmergency: (token: ActorToken, data: unknown) => service.resolveEmergency(token, data),
})
export async function executeHttp(
  service: MotoSOSService,
  verify: (token: string) => Promise<ActorToken>,
  input: { method: string; path: string; authorization?: string; origin?: string; body: unknown },
  origins: string[],
) {
  const headers: Record<string, string> = {
    'Cache-Control': 'private, no-store',
    'X-Content-Type-Options': 'nosniff',
    Vary: 'Origin',
  }
  if (input.origin) {
    if (!origins.includes(input.origin))
      return {
        status: 403,
        headers,
        body: { error: { code: 'permission-denied', message: 'Origen no autorizado.' } },
      }
    headers['Access-Control-Allow-Origin'] = input.origin
    headers['Access-Control-Allow-Headers'] = 'Authorization, Content-Type'
    headers['Access-Control-Allow-Methods'] = 'POST, GET, OPTIONS'
  }
  if (input.method === 'OPTIONS') return { status: 204, headers, body: null }
  try {
    if (!input.authorization?.startsWith('Bearer '))
      throw new ServiceError('unauthenticated', 'Debes iniciar sesión.')
    let token: ActorToken
    try {
      token = await verify(input.authorization.slice(7))
    } catch {
      throw new ServiceError('unauthenticated', 'La sesión venció o fue revocada.')
    }
    const evidence = input.path.match(/^\/evidence\/([\w-]{1,128})$/)
    if (input.method === 'GET' && evidence?.[1])
      return {
        status: 200,
        headers: { ...headers, 'Content-Type': 'image/jpeg' },
        body: await service.evidence(token, evidence[1]),
      }
    const name = input.path.replace(/^\/api\//, '')
    const actions = methods(service)
    if (input.method !== 'POST' || !Object.hasOwn(actions, name))
      throw new ServiceError('not-found', 'Operación no disponible.')
    const action = actions[name as keyof typeof actions]
    return {
      status: 200,
      headers: { ...headers, 'Content-Type': 'application/json' },
      body: { data: await action(token, input.body) },
    }
  } catch (error) {
    const known =
      error instanceof ServiceError
        ? error
        : new ServiceError('internal', 'El servidor no pudo completar la operación.')
    const statuses: Record<string, number> = {
      unauthenticated: 401,
      'permission-denied': 403,
      'not-found': 404,
      'invalid-argument': 400,
      'resource-exhausted': 429,
      unavailable: 503,
      aborted: 409,
      'already-exists': 409,
      'deadline-exceeded': 408,
    }
    return {
      status: statuses[known.code] ?? 500,
      headers: { ...headers, 'Content-Type': 'application/json' },
      body: { error: { code: known.code, message: known.message } },
    }
  }
}
