/*
 * PROYECTO: MotoSOS
 * MATERIA: Sistemas Programables
 * INTEGRANTES:
 * Alan Mauricio Martínez Coronado — 23240005
 * Emmanuel Alejandro García Silva — 23240007
 * Cristobal Guerrero Fernandez — 23240014
 * OBJETIVO: Implementar el servicio local lan config del gateway web.
 */
import { networkInterfaces } from 'node:os'
import { isIP } from 'node:net'
import { resolve } from 'node:path'

export function privateIPv4(value) {
  if (typeof value !== 'string') return false
  const address = value.replace(/^::ffff:/i, '')
  if (isIP(address) !== 4) return false
  const [a, b] = address.split('.').map(Number)
  return a === 127 || a === 10 || (a === 172 && b >= 16 && b <= 31) || (a === 192 && b === 168)
}
export function lanInterfaces(interfaces = networkInterfaces()) {
  return Object.entries(interfaces).flatMap(([name, addresses]) =>
    (addresses ?? [])
      .filter(
        (address) => address.family === 'IPv4' && !address.internal && privateIPv4(address.address),
      )
      .map((address) => ({ name, address: address.address })),
  )
}
export function lanConfig(env = process.env, interfaces = networkInterfaces()) {
  const host = env.MOTOSOS_LAN_HOST || '127.0.0.1',
    port = Number(env.MOTOSOS_LAN_PORT || 8443)
  if (
    !privateIPv4(host) ||
    (!host.startsWith('127.') && !lanInterfaces(interfaces).some((item) => item.address === host))
  )
    throw new Error(
      'MOTOSOS_LAN_HOST debe ser una IPv4 privada asignada a esta computadora. No se admite 0.0.0.0.',
    )
  if (!Number.isInteger(port) || port < 1 || port > 65535) throw new Error('Puerto LAN inválido.')
  let target = null
  if (env.MOTOSOS_LAN_API_TARGET) {
    target = new URL(env.MOTOSOS_LAN_API_TARGET)
    if (
      !['http:', 'https:'].includes(target.protocol) ||
      !['127.0.0.1', '[::1]'].includes(target.hostname) ||
      target.username ||
      target.password ||
      target.pathname !== '/' ||
      target.search ||
      target.hash
    )
      throw new Error(
        'El destino administrativo debe ser una URL de loopback sin ruta ni credenciales.',
      )
  }
  return {
    host,
    port,
    origin: `https://${host}:${port}`,
    target,
    dist: resolve(env.MOTOSOS_LAN_DIST_DIR || '.lan-dist'),
    cert: env.MOTOSOS_LAN_TLS_CERT ? resolve(env.MOTOSOS_LAN_TLS_CERT) : null,
    key: env.MOTOSOS_LAN_TLS_KEY ? resolve(env.MOTOSOS_LAN_TLS_KEY) : null,
  }
}
