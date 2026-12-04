/*
 * PROYECTO: MotoSOS
 * MATERIA: Sistemas Programables
 * INTEGRANTES:
 * Alan Mauricio Martínez Coronado — 23240005
 * Emmanuel Alejandro García Silva — 23240007
 * Cristobal Guerrero Fernandez — 23240014
 * OBJETIVO: Verificar history admin compatibility mediante pruebas automatizadas.
 */
import { renderHook, waitFor } from '@testing-library/react'
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'
import { useEmergencyHistory } from '@/hooks/useEmergencyHistory'
import { useRealtimeResource } from '@/hooks/useRealtimeResource'

const fixture = vi.hoisted(() => ({
  admin: true,
  allowed: true,
  ready: false,
  denyMeta: true,
  subscriptions: [] as { path: string; constraints?: unknown[] }[],
  event: {
    timestamp: 100,
    tipo: 'EMERGENCIA_CONFIRMADA',
    estado: 'NOTIFICADO',
    latitud: 21,
    longitud: -101,
    analisis_ia: { estado: 'OK' },
    foto_storage: { estado: 'GUARDADO', ruta: 'moto_sos/evidencias/event.jpg' },
  },
}))
vi.mock('@/features/auth/AuthContext', () => ({
  useAuth: () => ({
    user: { uid: 'owner-fixture' },
    claims: { admin: fixture.admin, active: true },
    can: () => fixture.allowed,
  }),
}))
vi.mock('@/hooks/useOnlineStatus', () => ({ useOnlineStatus: () => true }))
vi.mock('@/services/firebase/config', () => ({
  isFirebaseConfigured: true,
  getFirebaseServices: () => ({ database: {} }),
}))
vi.mock('firebase/database', () => ({
  ref: (_database: unknown, path: string) => ({ path }),
  query: (target: { path: string }, ...constraints: unknown[]) => ({ ...target, constraints }),
  orderByChild: (value: string) => ({ orderByChild: value }),
  limitToLast: (value: number) => ({ limitToLast: value }),
  endBefore: (timestamp: number, key: string) => ({ endBefore: { timestamp, key } }),
  onValue: (
    target: { path: string; constraints?: unknown[] },
    success: (snapshot: any) => void,
    failure: (error: Error) => void,
  ) => {
    fixture.subscriptions.push(target)
    if (target.path === 'moto_sos/vistas/meta') {
      if (fixture.denyMeta)
        failure(Object.assign(new Error('permission_denied'), { code: 'PERMISSION_DENIED' }))
      else success({ child: () => ({ val: () => fixture.ready }) })
    } else if (
      target.path === 'moto_sos/historico_accidentes' ||
      target.path === 'moto_sos/vistas/fotografias'
    ) {
      success({
        exists: () => true,
        val: () => ({ event: fixture.event }),
        forEach: (callback: (child: unknown) => void) =>
          callback({ key: 'event', val: () => fixture.event }),
      })
    } else failure(Object.assign(new Error('permission_denied'), { code: 'PERMISSION_DENIED' }))
    return () => {}
  },
}))
beforeEach(() => {
  fixture.admin = true
  fixture.allowed = true
  fixture.ready = false
  fixture.denyMeta = true
  fixture.subscriptions = []
  vi.stubEnv('VITE_DATA_MODE', 'auto')
})
afterEach(() => vi.unstubAllEnvs())
describe('historial de administrador antes de migrar vistas', () => {
  it('conserva eventos y metadatos de fotografías sin atribuir al administrador una falta de permisos', async () => {
    const { result } = renderHook(() => useEmergencyHistory(3))
    await waitFor(() => expect(result.current.loading).toBe(false))
    expect(result.current.error).toBeNull()
    expect(result.current.events).toHaveLength(1)
    expect(result.current.events[0].foto_storage?.estado).toBe('GUARDADO')
    expect(result.current.events[0].analisis_ia?.estado).toBe('OK')
    const data = fixture.subscriptions.filter((target) => target.path !== 'moto_sos/vistas/meta')
    expect(data.length).toBeGreaterThan(0)
    for (const target of data) {
      expect(target.path).toBe('moto_sos/historico_accidentes')
      expect(target.constraints).toContainEqual({ limitToLast: 4 })
    }
  })
  it('un permiso individual de cámara nunca habilita la lectura legada completa', async () => {
    fixture.admin = false
    const { result } = renderHook(() => useRealtimeResource('photos', { limit: 4 }))
    await waitFor(() => expect(result.current.loading).toBe(false))
    expect(result.current.status).toBe('forbidden')
    expect(
      fixture.subscriptions.some((target) => target.path === 'moto_sos/historico_accidentes'),
    ).toBe(false)
  })
  it('las vistas listas conservan las lecturas separadas por permiso', async () => {
    fixture.admin = false
    fixture.ready = true
    fixture.denyMeta = false
    const { result } = renderHook(() => useRealtimeResource('photos', { limit: 4 }))
    await waitFor(() => expect(result.current.status).toBe('ready'))
    expect(
      fixture.subscriptions.some((target) => target.path === 'moto_sos/vistas/fotografias'),
    ).toBe(true)
    expect(
      fixture.subscriptions.some((target) => target.path === 'moto_sos/historico_accidentes'),
    ).toBe(false)
  })
  it('respeta el modo de vistas obligatorio y la revocación del acceso', async () => {
    vi.stubEnv('VITE_DATA_MODE', 'projections')
    const { result, unmount } = renderHook(() => useRealtimeResource('photos', { limit: 4 }))
    await waitFor(() => expect(result.current.loading).toBe(false))
    expect(
      fixture.subscriptions.some((target) => target.path === 'moto_sos/historico_accidentes'),
    ).toBe(false)
    unmount()
    fixture.subscriptions = []
    fixture.allowed = false
    const denied = renderHook(() => useRealtimeResource('photos', { limit: 4 }))
    await waitFor(() => expect(denied.result.current.status).toBe('forbidden'))
    expect(fixture.subscriptions).toHaveLength(0)
  })
  it('un índice de cámara aún sin preparar no se presenta como pérdida de privilegios administrativos', async () => {
    const { result } = renderHook(() => useRealtimeResource('lastPhoto'))
    await waitFor(() => expect(result.current.loading).toBe(false))
    expect(result.current.status).toBe('error')
    expect(result.current.error).toMatch(/preparar|configurar/)
    expect(result.current.error).not.toMatch(/no tiene permiso vigente/)
  })
})
