/*
 * PROYECTO: MotoSOS
 * MATERIA: Sistemas Programables
 * INTEGRANTES:
 * Alan Mauricio Martínez Coronado — 23240005
 * Emmanuel Alejandro García Silva — 23240007
 * Cristobal Guerrero Fernandez — 23240014
 * OBJETIVO: Automatizar el procedimiento backfill views del proyecto MotoSOS.
 */
import { createRequire } from 'node:module'
if (
  !process.env.FIREBASE_DATABASE_EMULATOR_HOST ||
  !process.env.GCLOUD_PROJECT?.startsWith('demo-')
) {
  if (!process.argv.includes('--live') || !process.argv.includes('--apply'))
    throw new Error(
      'Requires demo emulators by default. Live migration requires --live --apply and prior approval.',
    )
}
const require = createRequire(new URL('../functions/package.json', import.meta.url)),
  { getDatabase } = require('firebase-admin/database')
const { store } = await import('../functions/lib/runtime.js'),
  { projectEvent, telemetryProjection, gpsProjection } =
    await import('../functions/lib/core/projections.js')
const db = getDatabase()
await store.set('moto_sos/vistas/meta', { version: 1, completa: false })
await store.update({
  'moto_sos/vistas/telemetria': telemetryProjection(await store.get('moto_sos/telemetria_actual')),
  'moto_sos/vistas/gps': gpsProjection(await store.get('moto_sos/telemetria_actual')),
  'moto_sos/vistas/ultima_ubicacion': await store.get('moto_sos/ubicacion_ultima_valida'),
})
let cursor,
  count = 0
while (true) {
  let query = db.ref('moto_sos/historico_accidentes').orderByKey()
  if (cursor) query = query.startAfter(cursor)
  const page = await query.limitToFirst(100).get()
  const ids = []
  page.forEach((child) => {
    ids.push(child.key)
  })
  for (const id of ids) {
    await projectEvent(store, id)
    count++
  }
  if (ids.length < 100) break
  cursor = ids.at(-1)
}
await store.set('moto_sos/vistas/meta', { version: 1, completa: true, completada_en: Date.now() })
console.log(`Projected ${count} events in pages of 100. No legacy records removed.`)
process.exit(0)
