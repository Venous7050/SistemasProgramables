/*
 * PROYECTO: MotoSOS
 * MATERIA: Sistemas Programables
 * INTEGRANTES:
 * Alan Mauricio Martínez Coronado — 23240005
 * Emmanuel Alejandro García Silva — 23240007
 * Cristobal Guerrero Fernandez — 23240014
 * OBJETIVO: Verificar backend url mediante pruebas automatizadas.
 */
import { describe, expect, it } from 'vitest'
import { resolveBackendUrl } from '@/services/backendUrl'
describe('transporte administrativo local', () => {
  it('usa el mismo origen HTTPS para API y fotografías en la LAN', () => {
    expect(resolveBackendUrl('same-origin', 'https://192.168.1.10:8443', false)).toBe(
      'https://192.168.1.10:8443',
    )
    expect(resolveBackendUrl(undefined, 'https://192.168.1.10:8443', false)).toBeNull()
  })
  it('rechaza tokens por HTTP en IP privada incluso en desarrollo', () => {
    expect(() => resolveBackendUrl('same-origin', 'http://192.168.1.10:5173', true)).toThrow(
      /HTTPS/,
    )
    expect(() =>
      resolveBackendUrl('http://192.168.1.10:15002', 'https://192.168.1.10', true),
    ).toThrow(/HTTPS/)
  })
  it('solo conserva la excepción HTTP de loopback expresamente habilitada', () => {
    expect(resolveBackendUrl('http://127.0.0.1:15002', 'http://localhost:5173', true)).toBe(
      'http://127.0.0.1:15002',
    )
    expect(() =>
      resolveBackendUrl('http://127.0.0.1:15002', 'https://example.invalid', false),
    ).toThrow(/HTTPS/)
  })
  it('no acepta credenciales, tokens ni fragmentos incrustados en la URL', () => {
    for (const value of [
      'https://user:secret@example.invalid',
      'https://example.invalid/?token=secret',
      'https://example.invalid/#secret',
    ])
      expect(() => resolveBackendUrl(value, 'https://example.invalid', false)).toThrow()
  })
})
