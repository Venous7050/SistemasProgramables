/*
 * PROYECTO: MotoSOS
 * MATERIA: Sistemas Programables
 * INTEGRANTES:
 * Alan Mauricio Martínez Coronado — 23240005
 * Emmanuel Alejandro García Silva — 23240007
 * Cristobal Guerrero Fernandez — 23240014
 * OBJETIVO: Implementar el servicio local bridge proxy del gateway web.
 */
import { request as httpRequest } from 'node:http'
import { runtimeConfig } from './runtime-config.mjs'

export function createBridgeProxy() {
  return (request, response, next) => {
    const path = (request.url || '/').split('?')[0]
    if (path === '/motosos-ready') {
      response.writeHead(200, { 'Content-Type': 'application/json', 'Cache-Control': 'no-store' })
      response.end(JSON.stringify({ role: 'motosos-web', pid: process.pid }))
      return
    }
    if (!/^\/(camera|api|evidence)(\/|$)/.test(path)) return next()
    const config = runtimeConfig()
    const upstream = httpRequest(
      new URL(request.url, config.gatewayOrigin),
      {
        method: request.method,
        headers: { ...request.headers, host: `127.0.0.1:${config.gatewayPort}` },
        timeout: path === '/camera/v1/capture' ? 125000 : 35000,
      },
      (incoming) => {
        response.writeHead(incoming.statusCode || 502, incoming.headers)
        incoming.pipe(response)
      },
    )
    upstream.on('error', () => {
      if (!response.headersSent)
        response.writeHead(503, { 'Content-Type': 'application/json', 'Cache-Control': 'no-store' })
      if (!response.writableEnded)
        response.end(
          JSON.stringify({
            error: {
              code: 'unavailable',
              message: 'El gateway del Bridge no responde. Ejecuta INICIAR_MOTOSOS_BRIDGE.bat.',
            },
          }),
        )
    })
    upstream.on('timeout', () => upstream.destroy())
    response.once('close', () => upstream.destroy())
    request.pipe(upstream)
  }
}
