/*
 * PROYECTO: MotoSOS
 * MATERIA: Sistemas Programables
 * INTEGRANTES:
 * Alan Mauricio Martínez Coronado — 23240005
 * Emmanuel Alejandro García Silva — 23240007
 * Cristobal Guerrero Fernandez — 23240014
 * OBJETIVO: Verificar config mediante pruebas automatizadas.
 */
// @vitest-environment node
import { describe, expect, it } from 'vitest'
import { lanConfig, lanInterfaces, privateIPv4 } from '../../server/lan-config.mjs'
const interfaces = { WiFi: [{ family: 'IPv4', internal: false, address: '192.168.20.10' }] }
describe('configuración LAN', () => {
  it('enumera IP privadas y admite loopback sin inventar la red del casco', () => {
    expect(lanInterfaces(interfaces)).toEqual([{ name: 'WiFi', address: '192.168.20.10' }])
    expect(lanConfig({}, interfaces).host).toBe('127.0.0.1')
    expect(lanConfig({ MOTOSOS_LAN_HOST: '192.168.20.10' }, interfaces).origin).toBe(
      'https://192.168.20.10:8443',
    )
  })
  it('rechaza IP públicas, interfaces ajenas y escucha en todas las interfaces', () => {
    for (const host of ['0.0.0.0', '8.8.8.8', '192.168.20.99', 'localhost'])
      expect(() => lanConfig({ MOTOSOS_LAN_HOST: host }, interfaces)).toThrow()
    expect(privateIPv4('::ffff:192.168.20.10')).toBe(true)
    expect(privateIPv4('172.32.0.1')).toBe(false)
  })
  it('el proxy apunta únicamente a un backend fijo de esta PC', () => {
    for (const target of [
      'http://example.invalid',
      'http://192.168.20.2',
      'http://127.0.0.1/api',
      'http://127.0.0.1?token=x',
      'http://user:secret@127.0.0.1',
    ])
      expect(() => lanConfig({ MOTOSOS_LAN_API_TARGET: target }, interfaces)).toThrow()
    expect(
      lanConfig({ MOTOSOS_LAN_API_TARGET: 'http://127.0.0.1:15002' }, interfaces).target.origin,
    ).toBe('http://127.0.0.1:15002')
  })
  it('valida el puerto antes de abrir una conexión', () => {
    for (const port of ['0', '70000', 'abc', '8443.5'])
      expect(() => lanConfig({ MOTOSOS_LAN_PORT: port }, interfaces)).toThrow()
  })
})
