/*
 * PROYECTO: MotoSOS
 * MATERIA: Sistemas Programables
 * INTEGRANTES:
 * Alan Mauricio Martínez Coronado — 23240005
 * Emmanuel Alejandro García Silva — 23240007
 * Cristobal Guerrero Fernandez — 23240014
 * OBJETIVO: Verificar camera recovery mediante pruebas automatizadas.
 */
import { act, renderHook } from '@testing-library/react'
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'
import { useCameraCapabilities } from '@/hooks/useCameraCapabilities'

vi.mock('@/services/firebase/config', () => ({
  getFirebaseServices: () => ({
    auth: { currentUser: { getIdToken: async () => 'fixture-token' } },
  }),
}))

describe('visor de camara con recuperación', () => {
  beforeEach(() => {
    vi.useFakeTimers()
    vi.stubEnv('VITE_CAMERA_GATEWAY_URL', 'https://gateway.example/camera/')
    vi.stubGlobal(
      'URL',
      class extends URL {
        static createObjectURL = vi.fn(() => 'blob:frame')
        static revokeObjectURL = vi.fn()
      },
    )
  })
  afterEach(() => {
    vi.useRealTimers()
    vi.unstubAllGlobals()
    vi.unstubAllEnvs()
    vi.restoreAllMocks()
  })
  it('recupera imagen después de desconexión y borra el fotograma al perder la red', async () => {
    let connected = false
    const fetcher = vi.fn(async (url: URL) => {
      if (url.pathname.endsWith('/sessions'))
        return {
          ok: true,
          status: 200,
          json: async () => ({ id: 'session-fixture' }),
        }
      return {
        ok: true,
        status: 200,
        json: async () => ({
          connected,
          camera: connected ? 'CONECTADA' : 'DESCONECTADA',
          jpeg: connected ? '/9j/2Q==' : null,
          yolo: 'ACTIVO',
          analysisFps: 3,
          objectCount: 1,
        }),
      }
    })
    vi.stubGlobal('fetch', fetcher)
    const { result, unmount } = renderHook(() => useCameraCapabilities())
    expect(result.current.state).toBe('paused')
    expect(fetcher).not.toHaveBeenCalled()
    act(() => result.current.startViewing())
    await act(async () => {
      await vi.advanceTimersByTimeAsync(1)
    })
    expect(result.current.state).toBe('disconnected')
    connected = true
    await act(async () => {
      await vi.advanceTimersByTimeAsync(2200)
    })
    expect(result.current.image).toBe('blob:frame')
    expect(result.current.livePreview).toBe(true)
    connected = false
    await act(async () => {
      await vi.advanceTimersByTimeAsync(300)
    })
    expect(result.current.image).toBeNull()
    expect(result.current.state).toBe('disconnected')
    expect(URL.revokeObjectURL).toHaveBeenCalled()
    unmount()
    expect(fetcher).toHaveBeenCalledWith(
      expect.any(URL),
      expect.objectContaining({ method: 'DELETE' }),
    )
    const count = fetcher.mock.calls.length
    await vi.advanceTimersByTimeAsync(20000)
    expect(fetcher).toHaveBeenCalledTimes(count)
  })
  it('detener la visualización elimina la sesión y no vuelve a analizar', async () => {
    const fetcher = vi.fn(async (url: URL) => ({
      ok: true,
      status: 200,
      json: async () =>
        url.pathname.endsWith('/sessions')
          ? { id: 'session-fixture' }
          : { connected: true, jpeg: '/9j/2Q==', yolo: 'ACTIVO', analysisFps: 3, objectCount: 0 },
    }))
    vi.stubGlobal('fetch', fetcher)
    const { result } = renderHook(() => useCameraCapabilities())
    await act(async () => {
      result.current.startViewing()
      await vi.advanceTimersByTimeAsync(1)
    })
    expect(result.current.analysis?.yolo).toBe('ACTIVO')
    act(() => result.current.stopViewing())
    expect(result.current.state).toBe('paused')
    expect(result.current.image).toBeNull()
    const count = fetcher.mock.calls.length
    await act(async () => {
      await vi.advanceTimersByTimeAsync(10000)
    })
    expect(fetcher).toHaveBeenCalledTimes(count)
  })
})
