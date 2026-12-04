/*
 * PROYECTO: MotoSOS
 * MATERIA: Sistemas Programables
 * INTEGRANTES:
 * Alan Mauricio Martínez Coronado — 23240005
 * Emmanuel Alejandro García Silva — 23240007
 * Cristobal Guerrero Fernandez — 23240014
 * OBJETIVO: Verificar device command service mediante pruebas automatizadas.
 */
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'
import { submitDeviceCommand } from '@/services/firebase/deviceCommands'

const { onValue, set } = vi.hoisted(() => ({ onValue: vi.fn(), set: vi.fn() }))
vi.mock('firebase/database', () => ({
  onValue,
  set,
  ref: (_: unknown, path: string) => path,
  serverTimestamp: () => ({ '.sv': 'timestamp' }),
}))
vi.mock('@/services/firebase/config', () => ({
  getFirebaseServices: () => ({ database: {}, auth: { currentUser: { uid: 'operador' } } }),
}))

describe('solicitud directa RTDB con vencimiento fijo', () => {
  beforeEach(() => {
    vi.useFakeTimers()
    onValue.mockReset().mockImplementation((_, callback) => {
      callback({ val: () => 12000 })
      return vi.fn()
    })
    set.mockReset().mockResolvedValue(undefined)
  })
  afterEach(() => vi.useRealTimers())
  it('usa fecha servidor, offset y UUID sin cambiar la ruta de comandos', async () => {
    const now = Date.now()
    const result = await submitDeviceCommand('ventilador', 'OFF')
    expect(onValue).toHaveBeenCalledExactlyOnceWith(
      '.info/serverTimeOffset',
      expect.any(Function),
      expect.any(Function),
      { onlyOnce: true },
    )
    expect(result.path).toBe(`moto_sos/solicitudes_comando/operador/${result.requestId}`)
    expect(set).toHaveBeenCalledExactlyOnceWith(result.path, {
      timestamp: { '.sv': 'timestamp' },
      expira_en: now + 27000,
      comando: 'ventilador',
      valor: 'OFF',
      estado: 'PENDIENTE',
    })
    expect(result.expiresAt).toBe(now + 15000)
  })
  it('libera la espera sin renovar TTL ni reintentar un envío indeterminado', async () => {
    set.mockReturnValue(new Promise(() => {}))
    const result = submitDeviceCommand('buzzer', 'ON')
    const assertion = expect(result).rejects.toThrow('indeterminado')
    await vi.advanceTimersByTimeAsync(15001)
    await assertion
    expect(set).toHaveBeenCalledTimes(1)
  })
})
