/*
 * PROYECTO: MotoSOS
 * MATERIA: Sistemas Programables
 * INTEGRANTES:
 * Alan Mauricio Martínez Coronado — 23240005
 * Emmanuel Alejandro García Silva — 23240007
 * Cristobal Guerrero Fernandez — 23240014
 * OBJETIVO: Automatizar el procedimiento seed demo del proyecto MotoSOS.
 */
import { createRequire } from 'node:module'
import { readFile } from 'node:fs/promises'
import { emulatorEnvironment, demoProject } from './demo-environment.mjs'
Object.assign(process.env, emulatorEnvironment)
// Install the proposed rules explicitly in this demo namespace as well as the
// CLI's default-rtdb namespace. A fixture must never depend on permissive defaults.
const rules = await fetch(`http://127.0.0.1:19000/.settings/rules.json?ns=${demoProject}`, {
  method: 'PUT',
  headers: { Authorization: 'Bearer owner', 'Content-Type': 'application/json' },
  body: await readFile('database.rules.json', 'utf8'),
})
if (!rules.ok) throw new Error(`Demo rules installation failed (${rules.status})`)
const require = createRequire(new URL('../functions/package.json', import.meta.url))
const { initializeApp } = require('firebase-admin/app'),
  { getAuth } = require('firebase-admin/auth'),
  { getDatabase } = require('firebase-admin/database')
const app = initializeApp(JSON.parse(emulatorEnvironment.FIREBASE_CONFIG)),
  auth = getAuth(app),
  db = getDatabase(app)
if (app.options.projectId !== demoProject) throw new Error('Demo project required')
const permissions = Object.fromEntries(
  [
    'ver_telemetria',
    'ver_ubicacion',
    'ver_emergencias',
    'ver_camara',
    'ver_ia',
    'enviar_comandos',
  ].map((p) => [p, true]),
)
for (const uid of ['qa-admin', 'qa-limited']) {
  const email = `${uid}@example.invalid`,
    displayName = uid === 'qa-admin' ? 'Administrador de prueba' : 'Cuenta limitada'
  try {
    await auth.createUser({ uid, email, displayName, password: 'Demo-only-2026!' })
  } catch (e) {
    if (e.code !== 'auth/uid-already-exists' && e.code !== 'auth/email-already-exists') throw e
  }
  await auth.updateUser(uid, { disabled: false, password: 'Demo-only-2026!' })
  await auth.setCustomUserClaims(uid, {
    motosos_active: true,
    motosos_reader: true,
    motosos_admin: uid === 'qa-admin',
    motosos_session_version: 1,
  })
  await db.ref(`moto_sos/usuarios/${uid}`).set({
    nombre: displayName,
    correo: email,
    rol: uid === 'qa-admin' ? 'admin' : 'usuario',
    activo: true,
    version_sesion: 1,
    permisos: uid === 'qa-admin' ? permissions : { ver_telemetria: true },
  })
}
const now = Date.now(),
  events = {}
for (let i = 0; i < 65; i++)
  events[`qa-event-${String(i).padStart(3, '0')}`] = {
    timestamp: now - i * 60000,
    tipo: i === 0 ? 'EMERGENCIA_CONFIRMADA' : 'SIMULACRO',
    estado: 'NOTIFICADO',
    temperatura: 24,
    bpm: 0,
    fuerza_g_reportada: 1.2,
    ...(i >= 25
      ? { latitud: 21.152456, longitud: -101.62569, ubicacion_tipo: 'ULTIMA_CONOCIDA' }
      : {}),
  }
await db.ref('moto_sos/historico_accidentes').set(events)
await db.ref('moto_sos/resoluciones').remove()
await db.ref('moto_sos/vistas').remove()
await db.ref('moto_sos/telemetria_actual').set({
  ultima_actualizacion: now - 3600000,
  estado_alerta: 'NORMAL',
  emergencia_confirmada: false,
  temperatura: 24,
  bpm: 0,
  fuerza_g: 0.12,
  latitud: 21.152456,
  longitud: -101.62569,
  gps_disponible: true,
  gps_ultima_confirmacion: now - 3600000,
  gps_estado: { fix: true, estado: 'FIX', edad_fix_seg: 0 },
})
await db
  .ref('moto_sos/ubicacion_ultima_valida')
  .set({ latitud: 21.152456, longitud: -101.62569, timestamp: now - 3600000 })
const { store } = await import('../functions/lib/runtime.js'),
  { backfillViews } = await import('../functions/lib/core/projections.js')
await backfillViews(store)
console.log(
  'Synthetic fixtures ready in demo emulators only. qa-admin@example.invalid / Demo-only-2026!',
)
await app.delete()
