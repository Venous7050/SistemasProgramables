/*
 * PROYECTO: MotoSOS
 * MATERIA: Sistemas Programables
 * INTEGRANTES:
 * Alan Mauricio Martínez Coronado — 23240005
 * Emmanuel Alejandro García Silva — 23240007
 * Cristobal Guerrero Fernandez — 23240014
 * OBJETIVO: Automatizar el procedimiento retention demo del proyecto MotoSOS.
 */
// Preview by default. Apply is deliberately limited to synthetic demo emulators.
import { createRequire } from 'node:module'
import { emulatorEnvironment } from './demo-environment.mjs'
Object.assign(process.env, emulatorEnvironment)
const require = createRequire(new URL('../functions/package.json', import.meta.url)),
  { initializeApp } = require('firebase-admin/app'),
  { getDatabase } = require('firebase-admin/database'),
  { getAuth } = require('firebase-admin/auth')
const app = initializeApp(JSON.parse(emulatorEnvironment.FIREBASE_CONFIG)),
  db = getDatabase(app)
const { terminalCommandExpired, proposedRetention } =
  await import('../functions/lib/core/retention.js')
const now = Date.now(),
  candidates = {}
const users = await getAuth(app).listUsers(100)
const uids = users.users.map((user) => user.uid)
for (const uid of uids) {
  const page = await db
    .ref(`moto_sos/solicitudes_comando/${uid}`)
    .orderByChild('timestamp')
    .endAt(now - proposedRetention.commandDays * 86400000)
    .limitToFirst(100)
    .get()
  page.forEach((child) => {
    if (terminalCommandExpired(child.val(), now))
      candidates[`moto_sos/solicitudes_comando/${uid}/${child.key}`] = null
  })
}
// Audit/photos/history are preview-policy only, never deleted by this command.
if (process.argv.includes('--apply-demo')) await db.ref().update(candidates)
console.log(
  JSON.stringify(
    {
      project: app.options.projectId,
      mode: process.argv.includes('--apply-demo') ? 'APPLY_DEMO' : 'DRY_RUN',
      maxUsers: 100,
      maxRequestsPerUser: 100,
      paths: Object.keys(candidates),
      policy: proposedRetention,
    },
    null,
    2,
  ),
)
await app.delete()
