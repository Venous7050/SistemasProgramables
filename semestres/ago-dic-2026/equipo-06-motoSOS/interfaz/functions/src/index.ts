/*
 * PROYECTO: MotoSOS
 * MATERIA: Sistemas Programables
 * INTEGRANTES:
 * Alan Mauricio Martínez Coronado — 23240005
 * Emmanuel Alejandro García Silva — 23240007
 * Cristobal Guerrero Fernandez — 23240014
 * OBJETIVO: Implementar index en el backend Firebase Functions.
 */
import { HttpsError, onCall, onRequest } from 'firebase-functions/v2/https'
import { onValueWritten } from 'firebase-functions/v2/database'
import { service, store, adminAuth } from './runtime.js'
import { ServiceError, type ActorToken } from './core/ports.js'
import { gpsProjection, projectEvent, telemetryProjection } from './core/projections.js'
import { executeHttp, methods } from './http.js'

const region = 'us-central1'
const project = process.env.GCLOUD_PROJECT ?? 'moto-sos-7b12e'
const origins = (
  process.env.MOTOSOS_ALLOWED_ORIGINS ??
  `http://127.0.0.1:5173,http://localhost:5173,https://${project}.web.app,https://${project}.firebaseapp.com`
).split(',')
const options = {
  region,
  cors: origins,
  enforceAppCheck: process.env.MOTOSOS_ENFORCE_APPCHECK === 'true',
}
function callable(name: keyof ReturnType<typeof methods>) {
  return onCall(options, async (request) => {
    if (!request.auth) throw new HttpsError('unauthenticated', 'Debes iniciar sesión.')
    const token = { ...request.auth.token, uid: request.auth.uid } as ActorToken
    try {
      return await methods(service)[name](token, request.data)
    } catch (error) {
      if (error instanceof ServiceError) throw new HttpsError(error.code, error.message)
      throw new HttpsError('internal', 'El servidor no pudo completar la operación.')
    }
  })
}
export const getServiceStatus = callable('getServiceStatus')
export const createUser = callable('createUser')
export const listUsers = callable('listUsers')
export const updateUserAccess = callable('updateUserAccess')
export const generateUserResetLink = callable('generateUserResetLink')
export const updateOwnProfile = callable('updateOwnProfile')
export const sendDeviceCommand = callable('sendDeviceCommand')
export const resumeAdminOperation = callable('resumeAdminOperation')
export const resolveEmergency = callable('resolveEmergency')

export const evidence = onRequest({ region, cors: origins }, async (request, response) => {
  const id = typeof request.query.eventId === 'string' ? request.query.eventId : ''
  const result = await executeHttp(
    service,
    async (token) => (await adminAuth.verifyIdToken(token, true)) as ActorToken,
    {
      method: request.method,
      path: `/evidence/${id}`,
      authorization: request.headers.authorization,
      origin: request.headers.origin,
      body: null,
    },
    origins,
  )
  response.set(result.headers).status(result.status)
  if (result.body instanceof Uint8Array) response.send(Buffer.from(result.body))
  else response.send(result.body)
})

export const projectTelemetry = onValueWritten(
  { region, ref: '/moto_sos/telemetria_actual' },
  async () => {
    const source = await store.get('moto_sos/telemetria_actual')
    await store.update({
      'moto_sos/vistas/telemetria': telemetryProjection(source),
      'moto_sos/vistas/gps': gpsProjection(source),
    })
  },
)
export const projectLocation = onValueWritten(
  { region, ref: '/moto_sos/ubicacion_ultima_valida' },
  async () => {
    await store.set(
      'moto_sos/vistas/ultima_ubicacion',
      (await store.get('moto_sos/ubicacion_ultima_valida')) ?? null,
    )
  },
)
export const projectEmergency = onValueWritten(
  { region, ref: '/moto_sos/historico_accidentes/{id}' },
  async (event) => {
    await projectEvent(store, event.params.id)
  },
)
