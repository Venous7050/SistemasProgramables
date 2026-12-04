/*
 * PROYECTO: MotoSOS
 * MATERIA: Sistemas Programables
 * INTEGRANTES:
 * Alan Mauricio Martínez Coronado — 23240005
 * Emmanuel Alejandro García Silva — 23240007
 * Cristobal Guerrero Fernandez — 23240014
 * OBJETIVO: Automatizar el procedimiento bootstrap admin del proyecto MotoSOS.
 */
import { applicationDefault, initializeApp } from 'firebase-admin/app'
import { getAuth } from 'firebase-admin/auth'
import { getDatabase } from 'firebase-admin/database'

function argument(name) {
  const index = process.argv.indexOf(`--${name}`)
  return index >= 0 ? process.argv[index + 1] : undefined
}

const email = argument('email')?.trim().toLowerCase()
const name = argument('name')?.trim()
const databaseURL = process.env.FIREBASE_DATABASE_URL
const projectId = process.env.GOOGLE_CLOUD_PROJECT || 'moto-sos-7b12e'

if (!email || !name || !databaseURL) {
  console.error(
    'Uso: FIREBASE_DATABASE_URL=https://... GOOGLE_APPLICATION_CREDENTIALS=... npm run bootstrap-admin -- --email correo --name "Nombre"',
  )
  process.exit(1)
}

initializeApp({ credential: applicationDefault(), databaseURL, projectId })
const auth = getAuth()
const db = getDatabase()

let user
try {
  user = await auth.getUserByEmail(email)
} catch (error) {
  if (error?.code !== 'auth/user-not-found') throw error
  user = await auth.createUser({ email, displayName: name, emailVerified: false })
}

await auth.updateUser(user.uid, { displayName: name, disabled: false })
await auth.setCustomUserClaims(user.uid, {
  motosos_admin: true,
  motosos_reader: true,
  motosos_active: true,
  motosos_session_version: 1,
})
await db.ref(`moto_sos/usuarios/${user.uid}`).set({
  nombre: name,
  correo: email,
  rol: 'admin',
  activo: true,
  version_sesion: 1,
  acceso_bloqueado: false,
  operacion_pendiente: null,
  fecha_creacion: Date.now(),
  ultimo_acceso: null,
  permisos: {
    ver_telemetria: true,
    ver_ubicacion: true,
    ver_emergencias: true,
    ver_camara: true,
    ver_ia: true,
    enviar_comandos: true,
  },
})

const link = await auth.generatePasswordResetLink(email)
console.log(`Administrador preparado: ${user.uid}`)
console.log('Enlace de activación (compártelo solo con el titular):')
console.log(link)
console.log('Después de iniciar sesión, fuerza una renovación del token para leer los claims.')
