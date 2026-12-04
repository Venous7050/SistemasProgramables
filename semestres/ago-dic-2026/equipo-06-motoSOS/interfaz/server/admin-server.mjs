/*
 * PROYECTO: MotoSOS
 * MATERIA: Sistemas Programables
 * INTEGRANTES:
 * Alan Mauricio Martínez Coronado — 23240005
 * Emmanuel Alejandro García Silva — 23240007
 * Cristobal Guerrero Fernandez — 23240014
 * OBJETIVO: Implementar el servicio local admin server del gateway web.
 */
import { createServer } from 'node:http'
import { createRequire } from 'node:module'
const require = createRequire(new URL('../functions/package.json', import.meta.url))
const { initializeApp } = require('firebase-admin/app')

const emulator =
  process.env.FIREBASE_AUTH_EMULATOR_HOST && process.env.FIREBASE_DATABASE_EMULATOR_HOST
const project = process.env.GCLOUD_PROJECT
if (!emulator || !project?.startsWith('demo-')) {
  if (!process.argv.includes('--live'))
    throw new Error(
      'El arranque predeterminado requiere emuladores y un proyecto demo-. La conexión productiva necesita aprobación y --live.',
    )
  if (!process.env.GOOGLE_APPLICATION_CREDENTIALS || !process.env.MOTOSOS_DATABASE_URL)
    throw new Error('Configura la identidad privada y la base en el entorno del servidor.')
}
const config = JSON.parse(process.env.FIREBASE_CONFIG || '{}')
initializeApp({
  ...config,
  projectId: project,
  databaseURL:
    process.env.MOTOSOS_DATABASE_URL ?? config.databaseURL ?? `https://${project}.firebaseio.com`,
  storageBucket: process.env.MOTOSOS_STORAGE_BUCKET ?? config.storageBucket,
})
const { service, adminAuth } = await import('../functions/lib/runtime.js')
const { executeHttp } = await import('../functions/lib/http.js')
const origins = (
  process.env.MOTOSOS_ALLOWED_ORIGINS ??
  'http://127.0.0.1:5173,http://localhost:5173,http://127.0.0.1:4173'
).split(',')
const server = createServer(async (request, response) => {
  let raw = ''
  try {
    for await (const chunk of request) {
      raw += chunk
      if (Buffer.byteLength(raw) > 128 * 1024) {
        response.writeHead(413)
        response.end()
        return
      }
    }
    let body = {}
    if (raw) {
      try {
        body = JSON.parse(raw)
      } catch {
        response.writeHead(400)
        response.end()
        return
      }
    }
    const url = new URL(request.url ?? '/', `http://${request.headers.host}`)
    const result = await executeHttp(
      service,
      (token) => adminAuth.verifyIdToken(token, true),
      {
        method: request.method ?? 'GET',
        path: url.pathname,
        authorization: request.headers.authorization,
        origin: request.headers.origin,
        body,
      },
      origins,
    )
    response.writeHead(result.status, result.headers)
    response.end(
      result.body instanceof Uint8Array
        ? result.body
        : result.body === null
          ? ''
          : JSON.stringify(result.body),
    )
  } catch {
    response.writeHead(500, { 'Content-Type': 'application/json', 'Cache-Control': 'no-store' })
    response.end(JSON.stringify({ error: { code: 'internal', message: 'Error del servidor.' } }))
  }
})
server.listen(Number(process.env.MOTOSOS_ADMIN_PORT ?? 15002), '127.0.0.1', () =>
  console.log('Servidor administrativo disponible en loopback. No publica MQTT.'),
)
for (const signal of ['SIGINT', 'SIGTERM'])
  process.on(signal, () => server.close(() => process.exit(0)))
