/*
 * PROYECTO: MotoSOS
 * MATERIA: Sistemas Programables
 * INTEGRANTES:
 * Alan Mauricio Martínez Coronado — 23240005
 * Emmanuel Alejandro García Silva — 23240007
 * Cristobal Guerrero Fernandez — 23240014
 * OBJETIVO: Verificar telemetry live state mediante pruebas automatizadas.
 */
import { act, renderHook } from '@testing-library/react'
import { afterEach, beforeEach, expect, it, vi } from 'vitest'
import { useTelemetry } from '@/hooks/useTelemetry'

const fixture = vi.hoisted(() => ({
  listeners: new Map<string, (snapshot: unknown) => void>(),
  stops: [] as string[],
}))
vi.mock('@/features/auth/AuthContext', () => ({
  useAuth: () => ({ user: { uid: 'test-reader' }, claims: { admin: false }, can: () => true }),
}))
vi.mock('@/hooks/useOnlineStatus', () => ({ useOnlineStatus: () => true }))
vi.mock('@/hooks/useFirebaseConnection', () => ({ useFirebaseConnection: () => true }))
vi.mock('@/services/firebase/config', () => ({
  isFirebaseConfigured: true,
  getFirebaseServices: () => ({ database: {} }),
}))
vi.mock('firebase/database', () => ({
  ref: (_db: unknown, path: string) => ({ path }),
  query: vi.fn(),
  endBefore: vi.fn(),
  limitToLast: vi.fn(),
  orderByChild: vi.fn(),
  onValue: (target: { path: string }, callback: (snapshot: unknown) => void) => {
    fixture.listeners.set(target.path, callback)
    if (target.path.endsWith('/meta')) callback({ child: () => ({ val: () => true }) })
    return () => {
      fixture.listeners.delete(target.path)
      fixture.stops.push(target.path)
    }
  },
}))
beforeEach(() => {
  fixture.listeners.clear()
  fixture.stops = []
  vi.useFakeTimers()
  vi.setSystemTime(new Date('2026-11-10T18:00:00Z'))
})
afterEach(() => vi.useRealTimers())
function update(value: unknown) {
  act(() =>
    fixture.listeners.get('moto_sos/vistas/telemetria')?.({
      val: () => value,
      exists: () => true,
    }),
  )
}
it('recibe lecturas consecutivas, caduca sin recarga y recupera la comunicacion', () => {
  const { result, unmount } = renderHook(() => useTelemetry())
  const reading = () => ({
    temperatura: 28,
    fuerza_g: 0.99,
    bpm: 0,
    dispositivo_estado: 'CONECTADO',
    dispositivo_ultima_confirmacion: Date.now(),
    ultima_actualizacion: Date.now(),
    estado_emergencia: 'NORMAL',
  })
  update(reading())
  expect(result.current.telemetry?.temperatura).toBe(28)
  expect(result.current.deviceConnected).toBe(true)
  expect(result.current.validBpm).toBeUndefined()
  act(() => vi.advanceTimersByTime(2000))
  update({ ...reading(), temperatura: 29 })
  expect(result.current.telemetry?.temperatura).toBe(29)
  act(() => vi.advanceTimersByTime(17000))
  expect(result.current.stale).toBe(true)
  expect(result.current.deviceConnected).toBe(false)
  update(reading())
  expect(result.current.stale).toBe(false)
  expect(result.current.deviceConnected).toBe(true)
  expect(fixture.listeners.size).toBe(2)
  unmount()
  expect(fixture.listeners.size).toBe(0)
  expect(fixture.stops).toHaveLength(2)
})
it('una actualizacion de telemetria no renueva una confirmacion antigua del ESP32', () => {
  const { result } = renderHook(() => useTelemetry())
  update({
    ultima_actualizacion: Date.now(),
    dispositivo_estado: 'CONECTADO',
    dispositivo_ultima_confirmacion: Date.now() - 60000,
  })
  expect(result.current.stale).toBe(false)
  expect(result.current.deviceConnected).toBe(false)
})
