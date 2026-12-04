/*
 * PROYECTO: MotoSOS
 * MATERIA: Sistemas Programables
 * INTEGRANTES:
 * Alan Mauricio Martínez Coronado — 23240005
 * Emmanuel Alejandro García Silva — 23240007
 * Cristobal Guerrero Fernandez — 23240014
 * OBJETIVO: Implementar el servicio local lan gateway del gateway web.
 */
import { createServer } from 'node:https'
import { request as httpRequest } from 'node:http'
import { request as httpsRequest } from 'node:https'
import { readFile, realpath, stat } from 'node:fs/promises'
import { extname, resolve, sep } from 'node:path'
import { pathToFileURL } from 'node:url'
import { lanConfig, privateIPv4 } from './lan-config.mjs'
import { createCameraHandler } from './camera-gateway.mjs'

const types = {
  '.html': 'text/html; charset=utf-8',
  '.js': 'text/javascript; charset=utf-8',
  '.css': 'text/css; charset=utf-8',
  '.json': 'application/json',
  '.webmanifest': 'application/manifest+json',
  '.png': 'image/png',
  '.svg': 'image/svg+xml',
  '.ico': 'image/x-icon',
  '.woff2': 'font/woff2',
  '.woff': 'font/woff',
}
const maxBody = 128 * 1024,
  maxResponse = 12 * 1024 * 1024
function json(response, status, code, message) {
  if (response.writableEnded || response.destroyed) return
  response.writeHead(status, {
    'Content-Type': 'application/json',
    'Cache-Control': 'private, no-store',
    'X-Content-Type-Options': 'nosniff',
  })
  response.end(JSON.stringify({ error: { code, message } }))
}
async function proxy(request, response, config, url) {
  const api = /^\/api\/[A-Za-z]{1,64}$/.test(url.pathname)
  const evidence = /^\/evidence\/[\w-]{1,128}$/.test(url.pathname)
  if (!api && !evidence) {
    json(response, 404, 'not-found', 'Ruta privada no disponible.')
    return
  }
  if (request.method !== (api ? 'POST' : 'GET')) {
    json(response, 405, 'invalid-argument', 'Método no permitido.')
    return
  }
  if (!config.target) {
    json(response, 503, 'unavailable', 'El backend local todavía no está configurado.')
    return
  }
  if (url.search) {
    json(response, 400, 'invalid-argument', 'No se aceptan parámetros en esta ruta privada.')
    return
  }
  const chunks = []
  let length = 0
  for await (const chunk of request) {
    length += chunk.length
    if (length > maxBody) {
      json(response, 413, 'invalid-argument', 'La solicitud supera el límite permitido.')
      return
    }
    chunks.push(chunk)
  }
  await new Promise((resolveRequest) => {
    const headers = {
      'Content-Type': 'application/json',
      ...(request.headers.authorization ? { Authorization: request.headers.authorization } : {}),
      ...(request.headers.origin ? { Origin: request.headers.origin } : {}),
    }
    const upstream = (config.target.protocol === 'https:' ? httpsRequest : httpRequest)(
      new URL(url.pathname, config.target),
      { method: request.method, headers, timeout: 10000 },
      (incoming) => {
        const bytes = []
        let size = 0
        incoming.on('data', (chunk) => {
          size += chunk.length
          if (size > maxResponse) {
            incoming.destroy()
            json(
              response,
              502,
              'unavailable',
              'La respuesta del backend supera el límite permitido.',
            )
            resolveRequest()
            return
          }
          bytes.push(chunk)
        })
        incoming.on('end', () => {
          if (response.writableEnded || response.destroyed) {
            resolveRequest()
            return
          }
          if ((incoming.statusCode ?? 500) >= 300 && (incoming.statusCode ?? 500) < 400) {
            json(response, 502, 'unavailable', 'El backend devolvió una redirección inesperada.')
            resolveRequest()
            return
          }
          response.writeHead(incoming.statusCode ?? 502, {
            'Content-Type': incoming.headers['content-type'] || 'application/json',
            'Cache-Control': 'private, no-store',
            'X-Content-Type-Options': 'nosniff',
          })
          response.end(Buffer.concat(bytes))
          resolveRequest()
        })
        incoming.on('error', () => {
          json(response, 503, 'unavailable', 'El backend local no completó la respuesta.')
          resolveRequest()
        })
      },
    )
    upstream.on('timeout', () => upstream.destroy(new Error('Timeout')))
    upstream.on('error', () => {
      json(response, 503, 'unavailable', 'El backend local no está disponible.')
      resolveRequest()
    })
    response.once('close', () => upstream.destroy())
    upstream.end(Buffer.concat(chunks))
  })
}
export async function createLanServer(config) {
  const camera = config.cameraHandler || createCameraHandler()
  if (!config.cert || !config.key)
    throw new Error(
      'Configura MOTOSOS_LAN_TLS_CERT y MOTOSOS_LAN_TLS_KEY. No se publican sesiones por HTTP en la LAN.',
    )
  const [cert, key, dist] = await Promise.all([
    readFile(config.cert),
    readFile(config.key),
    realpath(config.dist),
  ])
  const marker = JSON.parse(await readFile(resolve(dist, 'lan-build.json'), 'utf8'))
  if (marker.target !== 'lan' || marker.adminApi !== 'same-origin')
    throw new Error('Se requiere un build generado con npm run build:lan.')
  const hosting = JSON.parse(await readFile(new URL('../firebase.json', import.meta.url), 'utf8'))
  const security = Object.fromEntries(
    hosting.hosting.headers
      .find((item) => item.source === '**')
      .headers.map((item) => [item.key, item.value]),
  )
  const server = createServer(
    { cert, key, minVersion: 'TLSv1.2', requestTimeout: 15000, headersTimeout: 10000 },
    async (request, response) => {
      try {
        for (const [name, value] of Object.entries(security)) response.setHeader(name, value)
        if (!privateIPv4(request.socket.remoteAddress)) {
          json(response, 403, 'permission-denied', 'Acceso limitado a la red privada.')
          return
        }
        if (request.headers.host?.toLowerCase() !== new URL(config.origin).host.toLowerCase()) {
          json(response, 421, 'permission-denied', 'Host no permitido.')
          return
        }
        if (request.headers.origin && request.headers.origin !== config.origin) {
          json(response, 403, 'permission-denied', 'Origen no permitido.')
          return
        }
        const url = new URL(request.url ?? '/', config.origin)
        if (url.origin !== config.origin) {
          json(response, 400, 'invalid-argument', 'URL no válida.')
          return
        }
        if (/^\/camera(\/|$)/.test(url.pathname)) {
          await camera(request, response, url)
          return
        }
        if (/^\/(api|evidence)(\/|$)/.test(url.pathname)) {
          await proxy(request, response, config, url)
          return
        }
        if (!['GET', 'HEAD'].includes(request.method)) {
          json(response, 405, 'invalid-argument', 'Método no permitido.')
          return
        }
        let name = decodeURIComponent(url.pathname)
        if (
          name.includes('\\') ||
          name.includes('\0') ||
          name.split('/').some((part) => part.startsWith('.'))
        ) {
          json(response, 404, 'not-found', 'Recurso no disponible.')
          return
        }
        let path
        if (name === '/' || (!extname(name) && !/^\/(assets|icons)(\/|$)/.test(name))) {
          path = resolve(dist, 'index.html')
          name = '/index.html'
        } else if (
          /^\/(?:index\.html|sw\.js|registerSW\.js|manifest\.webmanifest|workbox-[\w-]+\.js)$/.test(
            name,
          ) ||
          /^\/(assets|icons)\/.+\.(js|css|png|svg|ico|woff2?)$/.test(name)
        )
          path = resolve(dist, `.${name}`)
        else {
          json(response, 404, 'not-found', 'Recurso no disponible.')
          return
        }
        const actual = await realpath(path).catch(() => null)
        if (!actual || !actual.startsWith(dist + sep) || !(await stat(actual)).isFile()) {
          json(response, 404, 'not-found', 'Recurso no disponible.')
          return
        }
        const bytes = await readFile(actual)
        response.writeHead(200, {
          'Content-Type': types[extname(actual)] || 'application/octet-stream',
          'Content-Length': bytes.length,
          'Cache-Control': /^\/assets\/.+-[\w-]+\.(js|css|woff2?)$/.test(name)
            ? 'public, max-age=31536000, immutable'
            : name === '/index.html'
              ? 'no-cache'
              : 'no-store',
        })
        response.end(request.method === 'HEAD' ? undefined : bytes)
      } catch {
        json(response, 500, 'internal', 'No se pudo completar la solicitud local.')
      }
    },
  )
  return server
}
if (process.argv[1] && import.meta.url === pathToFileURL(resolve(process.argv[1])).href) {
  try {
    const config = lanConfig(),
      server = await createLanServer(config)
    server.on('error', () => {
      console.error('No se pudo abrir el servidor LAN. Revisa IP, puerto y certificado.')
      process.exitCode = 1
    })
    server.listen(config.port, config.host, () => {
      console.log(`MotoSOS en la red local: ${config.origin}`)
      console.log(
        config.target
          ? 'API dirigida al backend de esta PC.'
          : 'Backend pendiente: las operaciones privadas responderán no disponible.',
      )
    })
    for (const signal of ['SIGINT', 'SIGTERM'])
      process.on(signal, () => {
        server.close()
        server.closeAllConnections()
      })
  } catch (error) {
    console.error(error.message)
    process.exitCode = 1
  }
}
