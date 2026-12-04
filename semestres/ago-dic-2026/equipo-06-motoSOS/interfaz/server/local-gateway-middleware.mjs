/*
 * PROYECTO: MotoSOS
 * MATERIA: Sistemas Programables
 * INTEGRANTES:
 * Alan Mauricio Martínez Coronado — 23240005
 * Emmanuel Alejandro García Silva — 23240007
 * Cristobal Guerrero Fernandez — 23240014
 * OBJETIVO: Implementar el servicio local local gateway middleware del gateway web.
 */
import { readFile } from 'node:fs/promises'
import { createRequire } from 'node:module'
import { dirname, resolve } from 'node:path'
import { fileURLToPath } from 'node:url'
import { parseEnv } from 'node:util'
import { createCameraHandler } from './camera-gateway.mjs'

const require = createRequire(new URL('../functions/package.json', import.meta.url))
const defaultBridge = resolve(dirname(fileURLToPath(import.meta.url)), '../../servidor')
const defaultDatabaseUrl = 'https://moto-sos-7b12e-default-rtdb.firebaseio.com'

let runtimePromise = null

async function getLocalRuntime(envFile) {
  if (runtimePromise) return runtimePromise
  runtimePromise = (async () => {
    const rawEnv = await readFile(envFile, 'utf8').catch(() => '')
    const values = {
      FIREBASE_DATABASE_URL: defaultDatabaseUrl,
      ...parseEnv(rawEnv),
      ...process.env,
    }
    if (!values.FIREBASE_DATABASE_URL) values.FIREBASE_DATABASE_URL = defaultDatabaseUrl

    const { getApps, initializeApp, cert } = require('firebase-admin/app')
    const { getAuth } = require('firebase-admin/auth')
    const { getDatabase } = require('firebase-admin/database')

    let app = getApps().find((candidate) => candidate.name === 'motosos-local-backend')
    if (!app) {
      const credentialPath = resolve(
        dirname(envFile),
        values.FIREBASE_CREDENTIALS || 'secrets/serviceAccountKey.json',
      )
      const account = JSON.parse(await readFile(credentialPath, 'utf8'))
      app = initializeApp(
        {
          credential: cert(account),
          databaseURL: values.FIREBASE_DATABASE_URL,
          ...(values.FIREBASE_STORAGE_BUCKET
            ? { storageBucket: values.FIREBASE_STORAGE_BUCKET }
            : {}),
        },
        'motosos-local-backend',
      )
    }

    const auth = getAuth(app)
    const db = getDatabase(app)
    const store = {
      async get(path) {
        return (await db.ref(path).get()).val()
      },
      async set(path, value) {
        await db.ref(path).set(value)
      },
      async update(updates) {
        await db.ref().update(updates)
      },
      async transaction(path, change) {
        const result = await db.ref(path).transaction(change)
        return { committed: result.committed, value: result.snapshot.val() }
      },
    }

    const { MotoSOSService } = await import('../functions/lib/core/service.js')
    const { localEvidenceStorage } = await import('../functions/lib/core/local-evidence.js')
    const { executeHttp } = await import('../functions/lib/http.js')

    const evidenceDir = resolve(dirname(envFile), 'evidencias')
    const storage = localEvidenceStorage(evidenceDir)
    const service = new MotoSOSService(store, auth, storage)

    return { auth, service, executeHttp }
  })().catch((error) => {
    runtimePromise = null
    throw error
  })
  return runtimePromise
}

export function createLocalGatewayMiddleware({
  envFile = resolve(process.env.MOTOSOS_BRIDGE_PATH || defaultBridge, '.env'),
} = {}) {
  const cameraHandler = createCameraHandler({ envFile })

  const middleware = async (request, response, next) => {
    const pathname = (request.url || '/').split('?')[0]
    if (!/^\/(camera|api|evidence)(\/|$)/.test(pathname)) {
      if (typeof next === 'function') next()
      return
    }

    const protocol = request.socket?.encrypted ? 'https' : 'http'
    const host = request.headers.host || '127.0.0.1:5173'
    const url = new URL(request.url || '/', `${protocol}://${host}`)
    const configuredOrigins = (
      process.env.MOTOSOS_ALLOWED_ORIGINS ||
      'http://localhost:5173,http://127.0.0.1:5173,http://localhost:4173,http://127.0.0.1:4173'
    )
      .split(',')
      .map((item) => item.trim())
      .filter(Boolean)
    const allowedOrigins = [...new Set([`${protocol}://${host}`, ...configuredOrigins])]

    if (request.headers.origin && !allowedOrigins.includes(request.headers.origin)) {
      response.writeHead(403, {
        'Content-Type': 'application/json',
        'Cache-Control': 'private, no-store',
        Vary: 'Origin',
      })
      response.end(
        JSON.stringify({
          error: { code: 'permission-denied', message: 'Origin not allowed' },
        }),
      )
      return
    }

    if (/^\/camera(\/|$)/.test(url.pathname)) {
      await cameraHandler(request, response, url)
      return
    }

    let raw = ''
    try {
      for await (const chunk of request) {
        raw += chunk
        if (Buffer.byteLength(raw) > 128 * 1024) {
          response.writeHead(413, {
            'Content-Type': 'application/json',
            'Cache-Control': 'private, no-store',
          })
          response.end(
            JSON.stringify({
              error: {
                code: 'invalid-argument',
                message: 'La solicitud supera el límite permitido.',
              },
            }),
          )
          return
        }
      }
      let body = {}
      if (raw) {
        try {
          body = JSON.parse(raw)
        } catch {
          response.writeHead(400, {
            'Content-Type': 'application/json',
            'Cache-Control': 'private, no-store',
          })
          response.end(
            JSON.stringify({
              error: { code: 'invalid-argument', message: 'Cuerpo JSON inválido.' },
            }),
          )
          return
        }
      }

      const { auth, service, executeHttp } = await getLocalRuntime(envFile)

      const result = await executeHttp(
        service,
        (token) => auth.verifyIdToken(token, true),
        {
          method: request.method ?? 'GET',
          path: url.pathname,
          authorization: request.headers.authorization,
          origin: request.headers.origin,
          body,
        },
        allowedOrigins,
      )

      if (url.pathname === '/api/getServiceStatus' && result.status === 200 && result.body?.data) {
        result.body.data.camera = {
          state: 'reachable',
          detail:
            'Gateway local autenticado disponible. La conexión del teléfono y YOLO se verifican al iniciar la visualización.',
          streaming: true,
        }
      }

      response.writeHead(result.status, result.headers)
      response.end(
        result.body instanceof Uint8Array
          ? Buffer.from(result.body)
          : result.body === null
            ? ''
            : JSON.stringify(result.body),
      )
    } catch {
      response.writeHead(503, {
        'Content-Type': 'application/json',
        'Cache-Control': 'private, no-store',
      })
      response.end(
        JSON.stringify({
          error: {
            code: 'unavailable',
            message: 'El backend local no pudo completar la solicitud.',
          },
        }),
      )
    }
  }
  middleware.prepareCamera = () => cameraHandler.prepare()
  middleware.close = () => cameraHandler.close()
  return middleware
}
