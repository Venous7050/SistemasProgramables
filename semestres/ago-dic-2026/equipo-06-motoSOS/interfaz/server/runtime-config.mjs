/*
 * PROYECTO: MotoSOS
 * MATERIA: Sistemas Programables
 * INTEGRANTES:
 * Alan Mauricio Martínez Coronado — 23240005
 * Emmanuel Alejandro García Silva — 23240007
 * Cristobal Guerrero Fernandez — 23240014
 * OBJETIVO: Resolver configuración y rutas compartidas del gateway y la interfaz.
 */
import { readFileSync } from 'node:fs'
import { resolve, dirname } from 'node:path'
import { fileURLToPath } from 'node:url'
import { parseEnv } from 'node:util'

export const webRoot = resolve(dirname(fileURLToPath(import.meta.url)), '..')
export const bridgeRoot = resolve(
  process.env.MOTOSOS_BRIDGE_PATH || resolve(webRoot, '../servidor'),
)
export const envFile = resolve(bridgeRoot, '.env')
export function runtimeConfig() {
  let content = ''
  try {
    content = readFileSync(envFile, 'utf8')
  } catch (error) {
    if (error.code !== 'ENOENT') throw error
  }
  const values = { ...parseEnv(content), ...process.env }
  const port = (key, fallback) => {
    const value = Number(values[key] || fallback)
    if (!Number.isInteger(value) || value < 1024 || value > 65535)
      throw new Error(`${key} no es un puerto permitido.`)
    return value
  }
  const gatewayPort = port('MOTOSOS_GATEWAY_PORT', 8765),
    webPort = port('MOTOSOS_WEB_PORT', 5173)
  if (gatewayPort === webPort)
    throw new Error('Los puertos del gateway y la web deben ser distintos.')
  return {
    gatewayPort,
    webPort,
    gatewayOrigin: `http://127.0.0.1:${gatewayPort}`,
    webOrigin: `http://127.0.0.1:${webPort}`,
  }
}
