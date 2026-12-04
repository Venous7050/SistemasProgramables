/*
 * PROYECTO: MotoSOS
 * MATERIA: Sistemas Programables
 * INTEGRANTES:
 * Alan Mauricio Martínez Coronado — 23240005
 * Emmanuel Alejandro García Silva — 23240007
 * Cristobal Guerrero Fernandez — 23240014
 * OBJETIVO: Implementar el servicio local views worker del gateway web.
 */
// Optional projection producer for the self-hosted Admin API. Bridge is unchanged.
import { createRequire } from 'node:module'
if (
  !process.env.FIREBASE_DATABASE_EMULATOR_HOST ||
  !process.env.GCLOUD_PROJECT?.startsWith('demo-')
) {
  if (!process.argv.includes('--live'))
    throw new Error(
      'Default requires demo emulators. Production migration needs separate authorization.',
    )
}
const require = createRequire(new URL('../functions/package.json', import.meta.url)),
  { getDatabase } = require('firebase-admin/database')
const { store } = await import('../functions/lib/runtime.js')
const { telemetryProjection, gpsProjection, projectEvent } =
  await import('../functions/lib/core/projections.js')
const db = getDatabase()
const run = (promise) =>
  promise.catch(() => {
    console.error('Projection failed; inspect server logs and retry backfill.')
    process.exitCode = 1
  })
// Three bounded/current subscriptions; older backfill is an explicit cursor job.
db.ref('moto_sos/telemetria_actual').on(
  'value',
  (snapshot) =>
    void run(
      store.update({
        'moto_sos/vistas/telemetria': telemetryProjection(snapshot.val()),
        'moto_sos/vistas/gps': gpsProjection(snapshot.val()),
      }),
    ),
)
db.ref('moto_sos/ubicacion_ultima_valida').on(
  'value',
  (snapshot) => void run(store.set('moto_sos/vistas/ultima_ubicacion', snapshot.val())),
)
const tail = db.ref('moto_sos/historico_accidentes').orderByChild('timestamp').limitToLast(100)
for (const event of ['child_added', 'child_changed', 'child_removed'])
  tail.on(event, (snapshot) => void run(projectEvent(store, snapshot.key)))
console.log(
  'Projection tail active (100 events). Use the backfill cursor job for older corrections.',
)
