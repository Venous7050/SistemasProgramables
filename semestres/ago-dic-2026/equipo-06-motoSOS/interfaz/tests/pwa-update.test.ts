/*
 * PROYECTO: MotoSOS
 * MATERIA: Sistemas Programables
 * INTEGRANTES:
 * Alan Mauricio Martínez Coronado — 23240005
 * Emmanuel Alejandro García Silva — 23240007
 * Cristobal Guerrero Fernandez — 23240014
 * OBJETIVO: Verificar pwa update mediante pruebas automatizadas.
 */
import { expect, it, vi } from 'vitest'
const mock = vi.hoisted(() => ({
  options: null as any,
  apply: vi.fn().mockResolvedValue(undefined),
}))
vi.mock('virtual:pwa-register', () => ({
  registerSW: (options: any) => {
    mock.options = options
    return mock.apply
  },
}))
import { startPwa, pwaUpdate } from '@/services/pwa'
it('ofrece, pospone y aplica una actualización sin recarga automática previa', async () => {
  startPwa()
  mock.options.onNeedRefresh()
  expect(pwaUpdate.snapshot().pending).toBe(true)
  expect(mock.apply).not.toHaveBeenCalled()
  pwaUpdate.postpone()
  expect(pwaUpdate.snapshot().postponed).toBe(true)
  await pwaUpdate.apply()
  expect(mock.apply).toHaveBeenCalledWith(true)
})
