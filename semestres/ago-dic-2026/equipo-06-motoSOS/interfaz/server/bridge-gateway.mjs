/*
 * PROYECTO: MotoSOS
 * MATERIA: Sistemas Programables
 * INTEGRANTES:
 * Alan Mauricio Martínez Coronado — 23240005
 * Emmanuel Alejandro García Silva — 23240007
 * Cristobal Guerrero Fernandez — 23240014
 * OBJETIVO: Implementar el servicio local bridge gateway del gateway web.
 */
import { createServer } from 'node:http'
import { writeFile, rename, access } from 'node:fs/promises'
import { createLocalGatewayMiddleware } from './local-gateway-middleware.mjs'
import { runtimeConfig, envFile } from './runtime-config.mjs'

const config = runtimeConfig()
const origins = [
  config.webOrigin,
  config.webOrigin.replace('127.0.0.1', 'localhost'),
  config.gatewayOrigin,
]
process.env.MOTOSOS_ALLOWED_ORIGINS = [
  ...new Set([...origins, ...(process.env.MOTOSOS_ALLOWED_ORIGINS || '').split(',')]),
].join(',')
const gateway = createLocalGatewayMiddleware({ envFile })
let closing = false,
  prepared = { modelLoaded: false, snapshot: false, video: false }
async function report(state) {
  if (!process.env.MOTOSOS_STATUS_FILE) return
  const file = process.env.MOTOSOS_STATUS_FILE
  await writeFile(
    file + '.tmp',
    JSON.stringify({
      service: 'camera_gateway',
      pid: process.pid,
      estado: state,
      actualizado: Date.now(),
      port: config.gatewayPort,
      ...prepared,
    }),
  )
  await rename(file + '.tmp', file)
}
const server = createServer((request, response) => {
  if (request.url === '/motosos-ready') {
    response.writeHead(200, { 'Content-Type': 'application/json', 'Cache-Control': 'no-store' })
    response.end(JSON.stringify({ role: 'motosos-gateway', pid: process.pid, ready: !closing }))
    return
  }
  if (!/^\/(camera|api|evidence)(\/|$)/.test(request.url || '')) {
    response.writeHead(404)
    response.end()
    return
  }
  void gateway(request, response, () => {
    response.writeHead(404)
    response.end()
  })
})
async function shutdown() {
  if (closing) return
  closing = true
  clearInterval(timer)
  await report('DETENIENDO').catch(() => {})
  gateway.close()
  server.close()
  server.closeAllConnections()
  await report('DETENIDO').catch(() => {})
  // Firebase Admin conserva sockets aunque HTTP y la camara ya esten cerrados.
  // Dar al worker privado tiempo de completar su cierre por EOF antes de salir.
  const exit = setTimeout(() => process.exit(0), 8000)
  exit.unref()
  process.exitCode = 0
}
const timer = setInterval(async () => {
  if (process.env.MOTOSOS_STOP_FILE) {
    try {
      await access(process.env.MOTOSOS_STOP_FILE)
      await shutdown()
      return
    } catch {
      /* No se solicito parada. */
    }
  }
  if (!closing) await report('DISPONIBLE').catch(() => {})
}, 2000)
timer.unref()
for (const signal of ['SIGINT', 'SIGTERM', 'SIGBREAK']) process.on(signal, () => void shutdown())
server.on('error', (error) => {
  console.error('Gateway:', error.code || error.name)
  process.exitCode = 1
  clearInterval(timer)
})
server.listen(config.gatewayPort, '127.0.0.1', async () => {
  console.log(`Gateway MotoSOS disponible en ${config.gatewayOrigin}`)
  await report('PREPARANDO').catch(() => {})
  try {
    prepared = await gateway.prepareCamera()
  } catch (error) {
    prepared = { ...prepared, preparationError: error.name }
  }
  console.log(JSON.stringify({ cameraStartup: prepared }))
  await report('DISPONIBLE').catch(() => {})
})
