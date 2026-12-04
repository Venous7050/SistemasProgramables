/*
 * PROYECTO: MotoSOS
 * MATERIA: Sistemas Programables
 * INTEGRANTES:
 * Alan Mauricio Martínez Coronado — 23240005
 * Emmanuel Alejandro García Silva — 23240007
 * Cristobal Guerrero Fernandez — 23240014
 * OBJETIVO: Verificar command ack mediante pruebas automatizadas.
 */
import { act, renderHook } from '@testing-library/react'
import { describe, expect, it, vi } from 'vitest'
import { useDeviceCommands } from '@/hooks/useDeviceCommands'

const { handlers } = vi.hoisted(() => ({
  handlers: new Map<string, (value: { val: () => unknown }) => void>(),
}))
vi.mock('firebase/database', () => ({
  ref: (_: unknown, path: string) => path,
  onValue: (path: string, handler: (value: { val: () => unknown }) => void) => {
    handlers.set(path, handler)
    return () => handlers.delete(path)
  },
}))
vi.mock('@/services/firebase/config', () => ({ getFirebaseServices: () => ({ database: {} }) }))
vi.mock('@/services/firebase/deviceCommands', () => ({
  submitDeviceCommand: async () => ({
    requestId: 'nuevo-uuid',
    path: 'request',
    expiresAt: Date.now() + 15000,
  }),
  commandErrorMessage: (error: Error) => error.message,
}))

describe('acuse ON/OFF sin UUID', () => {
  it('un ACK con mismo valor y fecha reciente no confirma otra solicitud', async () => {
    const { result, unmount } = renderHook(() => useDeviceCommands())
    await act(async () => {
      await result.current.send('buzzer', 'ON')
    })
    act(() => {
      handlers.get('request')?.({ val: () => ({ estado: 'PUBLICADO_MQTT' }) })
      handlers.get('moto_sos/actuadores_estado')?.({
        val: () => ({
          buzzer: {
            actuador: 'buzzer',
            valor: 'ON',
            estado: 'EJECUTADO',
            actualizado: Date.now(),
            salida_gpio: true,
          },
        }),
      })
    })
    expect(result.current.stage).toBe('PUBLICADO_MQTT')
    expect(result.current.actuators.buzzer?.estado).toBe('EJECUTADO')
    unmount()
  })
})
