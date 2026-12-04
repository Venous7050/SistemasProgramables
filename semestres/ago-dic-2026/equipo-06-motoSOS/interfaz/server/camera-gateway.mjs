/*
 * PROYECTO: MotoSOS
 * MATERIA: Sistemas Programables
 * INTEGRANTES:
 * Alan Mauricio Martínez Coronado — 23240005
 * Emmanuel Alejandro García Silva — 23240007
 * Cristobal Guerrero Fernandez — 23240014
 * OBJETIVO: Implementar el servicio local camera gateway del gateway web.
 */
// Read-only camera access and authenticated manual capture through the gateway.
import { randomUUID } from 'node:crypto'
import { mkdir, readFile, writeFile } from 'node:fs/promises'
import { createRequire } from 'node:module'
import { dirname, resolve } from 'node:path'
import { fileURLToPath } from 'node:url'
import { parseEnv } from 'node:util'
import { CameraVisionWorker } from './camera-vision-worker.mjs'
import { cameraSettingsRequest, cameraSettingsValues } from './camera-settings.mjs'
import { serveCameraStream } from './camera-stream.mjs'

const require = createRequire(new URL('../functions/package.json', import.meta.url))
const defaultBridge = resolve(dirname(fileURLToPath(import.meta.url)), '../../servidor')
const defaultDatabaseUrl = 'https://moto-sos-7b12e-default-rtdb.firebaseio.com'
const maxImage = 9_000_000
const failure = (code, message) => Object.assign(new Error(message), { code })

export async function cameraConfig(envFile, environment = process.env) {
  const values = {
    FIREBASE_DATABASE_URL: defaultDatabaseUrl,
    ...parseEnv((await readFile(envFile, 'utf8')).replace(/\r\n?/g, '\n')),
    ...environment,
  }
  if (!values.FIREBASE_DATABASE_URL) values.FIREBASE_DATABASE_URL = defaultDatabaseUrl
  const raw = values.CAMERA_BASE_URL?.trim().replace(/\/$/, '')
  const snapshot = raw ? raw + '/shot.jpg' : values.CAMERA_SNAPSHOT_URL
  const url = snapshot ? new URL(snapshot) : null
  if (!url) throw failure('unavailable', 'La cámara no está configurada.')
  if (
    !['http:', 'https:'].includes(url.protocol) ||
    url.username ||
    url.password ||
    url.search ||
    url.hash
  )
    throw failure('unavailable', 'Revisa la configuración de cámara del Bridge.')
  if (raw) {
    const base = new URL(raw)
    if (base.pathname !== '/')
      throw failure('unavailable', 'CAMERA_BASE_URL requiere sólo el origen.')
  }
  return { values, snapshot: url }
}

async function authorizeCamera(authorization, envFile, permission = 'ver_camara') {
  if (!authorization?.startsWith('Bearer '))
    throw failure('unauthenticated', 'Debes iniciar sesión.')
  const values = await cameraSettingsValues(envFile)
  if (!values.FIREBASE_DATABASE_URL) values.FIREBASE_DATABASE_URL = defaultDatabaseUrl
  const { getApps, initializeApp, cert } = require('firebase-admin/app')
  const { getAuth } = require('firebase-admin/auth')
  const { getDatabase } = require('firebase-admin/database')
  let app = getApps().find((candidate) => candidate.name === 'motosos-camera')
  if (!app) {
    const credential = resolve(
      dirname(envFile),
      values.FIREBASE_CREDENTIALS || 'secrets/serviceAccountKey.json',
    )
    const account = JSON.parse(await readFile(credential, 'utf8'))
    app = initializeApp(
      { credential: cert(account), databaseURL: values.FIREBASE_DATABASE_URL },
      'motosos-camera',
    )
  }
  const auth = getAuth(app)
  let token
  try {
    token = await auth.verifyIdToken(authorization.slice(7), true)
  } catch {
    throw failure('unauthenticated', 'La sesión venció o fue revocada.')
  }
  const { requirePermission } = await import('../functions/lib/core/access.js')
  await requirePermission(
    auth,
    { get: async (path) => (await getDatabase(app).ref(path).get()).val() },
    token,
    permission,
  )
  return { uid: token.uid, app }
}

async function persistCapture(registro, actor) {
  if (!actor?.app) throw failure('unavailable', 'No se pudo registrar la evidencia privada.')
  const { getDatabase } = require('firebase-admin/database')
  const { id, timestamp, tipo, foto_local, foto_anotada_local, foto_storage, analisis_ia } =
    registro
  await getDatabase(actor.app)
    .ref('moto_sos')
    .update({
      [`historico_accidentes/${id}`]: registro,
      [`vistas/fotografias/${id}`]: {
        timestamp,
        tipo,
        foto_local,
        foto_anotada_local,
        foto_storage,
      },
      [`vistas/analisis/${id}`]: { timestamp, tipo, analisis_ia },
      'vistas/ultima_fotografia': registro,
    })
}

const cameraRuntimes = (globalThis[Symbol.for('motosos.camera.runtimes')] ??= new Map())

function sharedRuntime(envFile) {
  if (!cameraRuntimes.has(envFile)) {
    cameraRuntimes.set(envFile, {
      vision: new CameraVisionWorker(dirname(envFile)),
      sessions: new Map(),
      values: {},
    })
  }
  return cameraRuntimes.get(envFile)
}

export async function fetchCameraSnapshot(url, fetcher = fetch) {
  const response = await fetcher(url, {
    signal: AbortSignal.timeout(6000),
    redirect: 'error',
    headers: { Accept: 'image/jpeg' },
    cache: 'no-store',
  })
  if (!response.ok || !response.headers.get('Content-Type')?.toLowerCase().startsWith('image/jpeg'))
    throw failure('unavailable', 'La cámara no entregó una fotografía JPEG.')
  const reader = response.body?.getReader()
  if (!reader) throw failure('unavailable', 'La cámara no entregó datos.')
  const chunks = []
  let size = 0
  try {
    while (true) {
      const item = await reader.read()
      if (item.done) break
      size += item.value.length
      if (size > maxImage) throw failure('unavailable', 'La captura supera el tamaño permitido.')
      chunks.push(item.value)
    }
  } finally {
    await reader.cancel().catch(() => {})
  }
  const bytes = Buffer.concat(chunks)
  if (
    bytes.length < 4 ||
    bytes[0] !== 0xff ||
    bytes[1] !== 0xd8 ||
    bytes.at(-2) !== 0xff ||
    bytes.at(-1) !== 0xd9
  )
    throw failure('unavailable', 'La cámara entregó una captura incompleta.')
  return bytes
}

export function createCameraHandler({
  envFile = resolve(process.env.MOTOSOS_BRIDGE_PATH || defaultBridge, '.env'),
  authorize = authorizeCamera,
  fetcher = fetch,
  vision,
  persist = persistCapture,
} = {}) {
  let pending = null
  const runtime = vision ? { vision, sessions: new Map(), values: {} } : sharedRuntime(envFile)
  const expireSessions = () => {
    const now = Date.now()
    for (const [id, session] of runtime.sessions)
      if (session.expires < now) runtime.sessions.delete(id)
    if (!runtime.sessions.size) {
      clearInterval(runtime.sweep)
      runtime.sweep = null
      void runtime.vision.release(runtime.values)
    }
  }
  const armSweep = () => {
    if (!runtime.sweep) {
      runtime.sweep = setInterval(expireSessions, 5000)
      runtime.sweep.unref?.()
    }
  }
  const handler = async (request, response, url) => {
    const headers = { 'Cache-Control': 'private, no-store', 'X-Content-Type-Options': 'nosniff' }
    const json = (status, body) => {
      if (response.destroyed || response.writableEnded) return
      response.writeHead(status, { ...headers, 'Content-Type': 'application/json' })
      response.end(JSON.stringify(body))
    }
    try {
      const isConfig =
        (['GET', 'PUT'].includes(request.method) && url.pathname === '/camera/v1/config') ||
        (request.method === 'POST' && url.pathname === '/camera/v1/config/probe')
      if (isConfig && !url.search) {
        const actor = await authorize(request.headers.authorization, envFile, 'admin')
        const result = await cameraSettingsRequest({
          envFile,
          actor,
          method: request.method,
          pathname: url.pathname,
          request,
          fetcher,
        })
        json(200, result)
        return
      }
      const isCapture = request.method === 'POST' && url.pathname === '/camera/v1/capture'
      const isStart = request.method === 'POST' && url.pathname === '/camera/v1/sessions'
      const sessionRoute = /^\/camera\/v1\/sessions\/([\w-]{36})(\/(?:frame|stream))?$/.exec(
        url.pathname,
      )
      const isFrame = request.method === 'GET' && sessionRoute?.[2] === '/frame'
      const isStream = request.method === 'GET' && sessionRoute?.[2] === '/stream'
      const isStop = request.method === 'DELETE' && sessionRoute && !sessionRoute[2]
      const isRead =
        request.method === 'GET' &&
        ['/camera/v1/capabilities', '/camera/v1/snapshot'].includes(url.pathname)
      if (url.search || (!isRead && !isCapture && !isStart && !isFrame && !isStream && !isStop)) {
        json(404, { error: { code: 'not-found', message: 'Ruta de cámara no disponible.' } })
        return
      }
      const actor = await authorize(request.headers.authorization, envFile)
      // Reopen for each poll: no stale address or dead persistent stream.
      const { snapshot, values } = await cameraConfig(envFile)
      runtime.values = values
      if (isStart) {
        if (!actor?.uid) throw failure('unauthenticated', 'Debes iniciar sesión.')
        // Bound abandoned sessions; frames renew a short lease.
        for (const [id, session] of runtime.sessions)
          if (session.expires < Date.now()) runtime.sessions.delete(id)
        if (runtime.sessions.size >= 8)
          throw failure('resource-exhausted', 'Se alcanzó el límite de visualizaciones.')
        const state = await runtime.vision.request('start', values)
        const id = randomUUID()
        runtime.sessions.set(id, { uid: actor.uid, expires: Date.now() + 20000 })
        armSweep()
        json(200, { id, ...state, streamTransport: 'ndjson' })
        return
      }
      if (isFrame || isStream || isStop) {
        const session = runtime.sessions.get(sessionRoute[1])
        if (!session || session.uid !== actor?.uid || session.expires < Date.now()) {
          json(404, { error: { code: 'not-found', message: 'La sesión de cámara terminó.' } })
          return
        }
        if (isStop) {
          session.expires = 0
          runtime.sessions.delete(sessionRoute[1])
          if (!runtime.sessions.size) {
            clearInterval(runtime.sweep)
            runtime.sweep = null
            await runtime.vision.release(values)
          }
          json(200, { stopped: true })
          return
        }
        session.expires = Date.now() + 20000
        if (isStream) {
          if (session.streaming)
            throw failure('resource-exhausted', 'Esta sesión ya tiene un flujo activo.')
          session.streaming = true
          try {
            await serveCameraStream({
              response,
              session,
              reauthorize: () => authorize(request.headers.authorization, envFile),
              readFrame: async () => {
                // Consumers within one display interval share the same worker request.
                if (!runtime.framePending && Date.now() - (runtime.frameReadAt || 0) > 40) {
                  runtime.framePending = runtime.vision
                    .request('frame', runtime.values)
                    .then((frame) => {
                      runtime.frameReadAt = Date.now()
                      runtime.latestFrame = frame
                      return frame
                    })
                    .finally(() => {
                      runtime.framePending = null
                    })
                }
                return runtime.framePending || runtime.latestFrame
              },
            })
          } finally {
            session.streaming = false
          }
          return
        }
        const frame = await runtime.vision.request('frame', values)
        json(200, frame)
        return
      }
      if (isCapture) {
        if (runtime.captureActive)
          throw failure('resource-exhausted', 'Ya hay una captura en proceso.')
        runtime.captureActive = true
        try {
          const result = await runtime.vision.request('capture', values)
          const bytes = Buffer.from(result.jpeg || '', 'base64')
          if (bytes.length < 4 || bytes.length > maxImage || bytes[0] !== 255 || bytes[1] !== 216)
            throw failure('unavailable', 'La cámara no entregó una captura válida.')
          const timestamp = Number.isSafeInteger(result.capturedAt) ? result.capturedAt : Date.now()
          const id = `manual_${timestamp}_${randomUUID().slice(0, 8)}`
          const evidenceDir = resolve(dirname(envFile), 'evidencias')
          await mkdir(evidenceDir, { recursive: true })
          const fileName = `${id}.jpg`
          await writeFile(resolve(evidenceDir, fileName), bytes)
          let annotated = null
          if (result.annotated) {
            const processed = Buffer.from(result.annotated, 'base64')
            if (processed.length > maxImage || processed[0] !== 255 || processed[1] !== 216)
              throw failure('unavailable', 'El análisis no entregó un JPEG válido.')
            annotated = `${id}_analizada.jpg`
            await writeFile(resolve(evidenceDir, annotated), processed)
          }
          const ruta = `moto_sos/evidencias/${fileName}`
          const registro = {
            id,
            timestamp,
            fecha_hora_local: new Date(timestamp).toISOString(),
            tipo: 'CAPTURA_MANUAL',
            estado: 'GUARDADO',
            ubicacion_tipo: 'NO_DISPONIBLE',
            foto_local: fileName,
            foto_anotada_local: annotated,
            foto_storage: {
              estado: 'GUARDADO',
              origen: 'LOCAL_PRIVADO',
              ruta,
              archivo_local: fileName,
            },
            analisis_ia: result.analysis,
          }
          // Acknowledge only after RTDB records and authorized views exist.
          await persist(registro, actor)
          json(200, {
            status: 'CAPTURED',
            id,
            timestamp,
            fecha_hora_local: registro.fecha_hora_local,
            size: bytes.length,
            ruta,
            analysis: result.analysis,
          })
          return
        } finally {
          runtime.captureActive = false
          if (!runtime.sessions.size) runtime.vision.retire()
        }
      }
      let bytes
      try {
        // Coalesce concurrent viewers; never retain frames after the request.
        if (!pending || pending.origin !== snapshot.href) {
          const current = { origin: snapshot.href, promise: null }
          current.promise = fetchCameraSnapshot(snapshot, fetcher).finally(() => {
            if (pending === current) pending = null
          })
          pending = current
        }
        bytes = await pending.promise
      } catch {
        if (url.pathname.endsWith('/capabilities')) {
          json(200, {
            connected: false,
            snapshot: false,
            streaming: true,
            livePreview: true,
            automaticAnalysis: true,
          })
          return
        }
        throw failure('unavailable', 'Cámara desconectada. Se reintentará la conexión.')
      }
      if (url.pathname.endsWith('/capabilities')) {
        json(200, {
          connected: true,
          snapshot: true,
          streaming: true,
          livePreview: true,
          automaticAnalysis: true,
        })
      } else {
        if (response.destroyed || response.writableEnded) return
        response.writeHead(200, {
          ...headers,
          'Content-Type': 'image/jpeg',
          'Content-Length': bytes.length,
        })
        response.end(bytes)
      }
    } catch (error) {
      if (!runtime.sessions.size) runtime.vision.retire?.()
      const status =
        error.code === 'unauthenticated'
          ? 401
          : error.code === 'permission-denied'
            ? 403
            : error.code === 'resource-exhausted'
              ? 429
              : error.code === 'invalid-argument'
                ? 400
                : 503
      if (response.headersSent) {
        if (!response.destroyed && !response.writableEnded) response.end()
        return
      }
      json(status, {
        error: {
          code: status === 503 ? 'unavailable' : error.code,
          message: status === 503 ? 'No se pudo acceder a la cámara.' : error.message,
        },
      })
    }
  }
  handler.prepare = async () => {
    const { values } = await cameraConfig(envFile)
    const result = await runtime.vision.request('prepare', values)
    runtime.prepared = result
    if (!runtime.sessions.size) runtime.vision.retire()
    return result
  }
  handler.close = () => {
    clearInterval(runtime.sweep)
    runtime.sessions.clear()
    runtime.vision.close()
  }
  return handler
}
