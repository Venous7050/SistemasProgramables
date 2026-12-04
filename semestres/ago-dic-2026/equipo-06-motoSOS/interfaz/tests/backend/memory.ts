/*
 * PROYECTO: MotoSOS
 * MATERIA: Sistemas Programables
 * INTEGRANTES:
 * Alan Mauricio Martínez Coronado — 23240005
 * Emmanuel Alejandro García Silva — 23240007
 * Cristobal Guerrero Fernandez — 23240014
 * OBJETIVO: Implementar memory en Interfaz\tests\backend.
 */
import type { AuthPort, StorePort, UserRecord } from '../../functions/src/core/ports'
import { ServiceError } from '../../functions/src/core/ports'

export class MemoryStore implements StorePort {
  data: Record<string, unknown> = {}
  private queue = Promise.resolve()
  async get(path: string): Promise<unknown> {
    let value: unknown = this.data
    for (const key of path.split('/').filter(Boolean)) {
      if (!value || typeof value !== 'object') return null
      value = (value as Record<string, unknown>)[key]
    }
    return value === undefined ? null : structuredClone(value)
  }
  async set(path: string, value: unknown) {
    const keys = path.split('/').filter(Boolean)
    let current = this.data
    for (const key of keys.slice(0, -1)) {
      if (!current[key] || typeof current[key] !== 'object') current[key] = {}
      current = current[key] as Record<string, unknown>
    }
    const last = keys.at(-1)!
    if (value === null) delete current[last]
    else current[last] = structuredClone(value)
  }
  async update(values: Record<string, unknown>) {
    for (const [path, value] of Object.entries(values)) await this.set(path, value)
  }
  async transaction<T>(path: string, change: (value: T | null) => T | undefined) {
    const before = this.queue
    let release!: () => void
    this.queue = new Promise<void>((resolve) => {
      release = resolve
    })
    await before
    try {
      const old = (await this.get(path)) as T | null
      const value = change(old)
      if (value === undefined) return { committed: false, value: old }
      await this.set(path, value)
      return { committed: true, value: structuredClone(value) }
    } finally {
      release()
    }
  }
}
export class MemoryAuth implements AuthPort {
  users = new Map<string, UserRecord>()
  creations = 0
  failClaimsOnce = false
  async getUser(uid: string) {
    const user = this.users.get(uid)
    if (!user) throw new ServiceError('not-found', 'No existe')
    return structuredClone(user)
  }
  async createUser(input: Parameters<AuthPort['createUser']>[0]) {
    if (this.users.has(input.uid)) throw new ServiceError('already-exists', 'Existe')
    this.creations++
    const user = { ...input }
    this.users.set(input.uid, user)
    return user
  }
  async updateUser(uid: string, input: { disabled?: boolean; displayName?: string }) {
    const user = await this.getUser(uid)
    this.users.set(uid, { ...user, ...input })
  }
  async setCustomUserClaims(uid: string, claims: Record<string, unknown>) {
    if (this.failClaimsOnce) {
      this.failClaimsOnce = false
      throw new Error('Simulated Auth failure')
    }
    const user = await this.getUser(uid)
    this.users.set(uid, { ...user, customClaims: claims })
  }
  async revokeRefreshTokens() {
    /* no external service */
  }
  async generatePasswordResetLink() {
    return 'https://example.invalid/local-only-reset'
  }
  async listUsers(limit: number, pageToken?: string) {
    const offset = Number(pageToken ?? 0),
      users = [...this.users.values()]
    return {
      users: users.slice(offset, offset + limit),
      pageToken: users.length > offset + limit ? String(offset + limit) : undefined,
    }
  }
}
