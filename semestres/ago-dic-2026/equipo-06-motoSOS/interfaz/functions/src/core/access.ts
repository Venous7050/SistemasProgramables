/*
 * PROYECTO: MotoSOS
 * MATERIA: Sistemas Programables
 * INTEGRANTES:
 * Alan Mauricio Martínez Coronado — 23240005
 * Emmanuel Alejandro García Silva — 23240007
 * Cristobal Guerrero Fernandez — 23240014
 * OBJETIVO: Implementar access en el backend Firebase Functions.
 */
import {
  ServiceError,
  type ActorToken,
  type AuthPort,
  type Profile,
  type StorePort,
} from './ports.js'
import type { Permission } from '../../../shared/contracts.js'

export async function currentAccess(auth: AuthPort, store: StorePort, token?: ActorToken) {
  if (!token) throw new ServiceError('unauthenticated', 'Debes iniciar sesión.')
  const [user, raw] = await Promise.all([
    auth.getUser(token.uid),
    store.get(`moto_sos/usuarios/${token.uid}`),
  ])
  const profile = raw as Profile | null
  const version = profile?.version_sesion ?? 0
  if (
    user.disabled ||
    profile?.activo !== true ||
    profile.acceso_bloqueado === true ||
    token.motosos_active !== true ||
    user.customClaims?.motosos_active !== true ||
    !(token.motosos_reader === true || token.motosos_admin === true) ||
    !(user.customClaims?.motosos_reader === true || user.customClaims?.motosos_admin === true) ||
    (token.motosos_session_version ?? 0) !== version ||
    (user.customClaims?.motosos_session_version ?? 0) !== version ||
    (profile.revocado_en !== undefined && (token.auth_time ?? 0) * 1000 <= profile.revocado_en)
  ) {
    throw new ServiceError(
      'permission-denied',
      'La sesión ya no tiene acceso. Vuelve a iniciar sesión.',
    )
  }
  const admin =
    profile.rol === 'admin' &&
    token.motosos_admin === true &&
    user.customClaims?.motosos_admin === true
  return { token, user, profile, admin }
}
export async function requirePermission(
  auth: AuthPort,
  store: StorePort,
  token: ActorToken | undefined,
  permission?: Permission | 'admin',
) {
  const access = await currentAccess(auth, store, token)
  if (
    permission === 'admin'
      ? !access.admin
      : permission && !access.admin && access.profile.permisos?.[permission] !== true
  )
    throw new ServiceError('permission-denied', 'No tienes permiso para realizar esta acción.')
  return access
}
