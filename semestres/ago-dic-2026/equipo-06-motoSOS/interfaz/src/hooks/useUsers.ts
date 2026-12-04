/*
 * PROYECTO: MotoSOS
 * MATERIA: Sistemas Programables
 * INTEGRANTES:
 * Alan Mauricio Martínez Coronado — 23240005
 * Emmanuel Alejandro García Silva — 23240007
 * Cristobal Guerrero Fernandez — 23240014
 * OBJETIVO: Consultar y sincronizar el estado de use Users en React.
 */
import { useCallback, useEffect, useRef, useState } from 'react'
import { adminService } from '@/services/admin'
import { errorMessage } from '@/utils/format'
import type { AccessInput, AdminUser, UserInput } from '../../shared/contracts'

export function useUsers(enabled: boolean) {
  const [users, setUsers] = useState<AdminUser[]>([]),
    [loading, setLoading] = useState(false),
    [busy, setBusy] = useState<string | null>(null),
    [error, setError] = useState<string | null>(null),
    [message, setMessage] = useState<string | null>(null),
    [activationLink, setActivationLink] = useState<string | null>(null),
    [next, setNext] = useState<string | undefined>()
  const operations = useRef(new Map<string, { signature: string; id: string }>())
  const mounted = useRef(true)
  useEffect(() => {
    mounted.current = true
    return () => {
      mounted.current = false
    }
  }, [])
  const load = useCallback(
    async (cursor?: string) => {
      if (!enabled) return
      setLoading(true)
      setError(null)
      try {
        const result = await adminService.list(cursor)
        if (mounted.current) {
          setUsers((previous) => (cursor ? [...previous, ...result.users] : result.users))
          setNext(result.nextPageToken)
        }
      } catch (cause) {
        if (mounted.current) setError(errorMessage(cause))
      } finally {
        if (mounted.current) setLoading(false)
      }
    },
    [enabled],
  )
  useEffect(() => {
    if (enabled) void load()
  }, [load, enabled])
  function idFor(key: string, payload: unknown) {
    const signature = JSON.stringify(payload),
      previous = operations.current.get(key)
    if (previous?.signature === signature) return previous.id
    const id = crypto.randomUUID()
    operations.current.set(key, { signature, id })
    return id
  }
  async function perform(key: string, action: () => Promise<void>) {
    if (busy || !enabled) return false
    setBusy(key)
    setError(null)
    setMessage(null)
    try {
      await action()
      operations.current.delete(key)
      await load()
      return true
    } catch (cause) {
      if (mounted.current) setError(errorMessage(cause))
      return false
    } finally {
      if (mounted.current) setBusy(null)
    }
  }
  return {
    users,
    loading,
    busy,
    error,
    message,
    activationLink,
    hasMore: Boolean(next),
    load: () => load(),
    loadMore: () => load(next),
    create: (input: Omit<UserInput, 'operationId'>) =>
      perform('create', async () => {
        const result = await adminService.create({ ...input, operationId: idFor('create', input) })
        setActivationLink(result.activationLink ?? null)
        setMessage(
          result.activationLink
            ? 'Cuenta creada. Comparte el enlace de activación únicamente con su titular.'
            : 'Cuenta creada. Puedes generar un enlace de recuperación desde su tarjeta.',
        )
      }),
    update: (
      user: AdminUser,
      changes: Partial<Pick<AccessInput, 'role' | 'active' | 'permissions'>>,
    ) =>
      perform(user.uid, async () => {
        const payload = {
          uid: user.uid,
          role: changes.role ?? user.role,
          active: changes.active ?? user.active,
          permissions: changes.permissions ?? user.permissions,
        }
        await adminService.update({ ...payload, operationId: idFor(user.uid, payload) })
        setMessage('Acceso actualizado. Las sesiones anteriores deben volver a iniciar sesión.')
      }),
    reset: (uid: string) =>
      perform(uid, async () => {
        setActivationLink(null)
        const result = await adminService.reset(uid)
        setActivationLink(result.resetLink)
        setMessage('Enlace de recuperación generado. Compártelo solo con su titular.')
      }),
    resume: (id: string) =>
      perform(id, async () => {
        await adminService.resume(id)
        setMessage('Operación reconciliada. El perfil refleja el resultado confirmado.')
      }),
  }
}
