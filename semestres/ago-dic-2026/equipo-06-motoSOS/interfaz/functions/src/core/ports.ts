/*
 * PROYECTO: MotoSOS
 * MATERIA: Sistemas Programables
 * INTEGRANTES:
 * Alan Mauricio Martínez Coronado — 23240005
 * Emmanuel Alejandro García Silva — 23240007
 * Cristobal Guerrero Fernandez — 23240014
 * OBJETIVO: Implementar ports en el backend Firebase Functions.
 */
import type { Permissions } from '../../../shared/contracts.js'

export interface UserRecord {
  uid: string
  email?: string
  displayName?: string
  disabled: boolean
  customClaims?: Record<string, unknown>
  metadata?: { creationTime?: string; lastSignInTime?: string }
}
export interface AuthPort {
  getUser(uid: string): Promise<UserRecord>
  createUser(input: {
    uid: string
    email: string
    displayName: string
    disabled: boolean
    emailVerified: boolean
  }): Promise<UserRecord>
  updateUser(uid: string, input: { disabled?: boolean; displayName?: string }): Promise<unknown>
  setCustomUserClaims(uid: string, claims: Record<string, unknown>): Promise<void>
  revokeRefreshTokens(uid: string): Promise<void>
  generatePasswordResetLink(email: string): Promise<string>
  listUsers(limit: number, pageToken?: string): Promise<{ users: UserRecord[]; pageToken?: string }>
}
export interface StorePort {
  get(path: string): Promise<unknown>
  set(path: string, value: unknown): Promise<void>
  update(values: Record<string, unknown>): Promise<void>
  transaction<T>(
    path: string,
    change: (current: T | null) => T | undefined,
  ): Promise<{ committed: boolean; value: T | null }>
}
export interface StoragePort {
  kind?: 'bucket' | 'local'
  available(): Promise<boolean>
  download(path: string, maxBytes: number): Promise<Uint8Array>
}
export interface ActorToken {
  uid: string
  email?: string
  auth_time?: number
  [claim: string]: unknown
}
export interface Profile {
  nombre?: string
  correo?: string
  rol?: 'admin' | 'usuario'
  activo?: boolean
  acceso_bloqueado?: boolean
  version_sesion?: number
  revocado_en?: number
  permisos?: Partial<Permissions>
  fecha_creacion?: number
}
export class ServiceError extends Error {
  constructor(
    public readonly code:
      | 'unauthenticated'
      | 'permission-denied'
      | 'failed-precondition'
      | 'invalid-argument'
      | 'unavailable'
      | 'resource-exhausted'
      | 'already-exists'
      | 'not-found'
      | 'deadline-exceeded'
      | 'internal'
      | 'aborted',
    message: string,
  ) {
    super(message)
  }
}
export function record(value: unknown): Record<string, unknown> {
  return value && typeof value === 'object' && !Array.isArray(value)
    ? (value as Record<string, unknown>)
    : {}
}
