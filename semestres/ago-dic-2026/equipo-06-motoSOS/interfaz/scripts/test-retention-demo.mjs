/*
 * PROYECTO: MotoSOS
 * MATERIA: Sistemas Programables
 * INTEGRANTES:
 * Alan Mauricio Martínez Coronado — 23240005
 * Emmanuel Alejandro García Silva — 23240007
 * Cristobal Guerrero Fernandez — 23240014
 * OBJETIVO: Verificar retention demo mediante pruebas automatizadas.
 */
import assert from 'node:assert/strict'
import { spawnSync } from 'node:child_process'
import { createRequire } from 'node:module'
import { emulatorEnvironment } from './demo-environment.mjs'
Object.assign(process.env, emulatorEnvironment)
const require = createRequire(new URL('../functions/package.json', import.meta.url)),
  { initializeApp } = require('firebase-admin/app'),
  { getDatabase } = require('firebase-admin/database')
const app = initializeApp(JSON.parse(emulatorEnvironment.FIREBASE_CONFIG)),
  db = getDatabase(app),
  root = db.ref('moto_sos/solicitudes_comando/qa-admin')
const old = {
  timestamp: Date.now() - 8 * 86400000,
  expira_en: Date.now() - 8 * 86400000 + 15000,
  comando: 'buzzer',
  valor: 'OFF',
}
await root.child('qa-retention-terminal').set({ ...old, estado: 'EXPIRADO' })
await root.child('qa-retention-pending').set({ ...old, estado: 'PENDIENTE' })
for (const apply of [false, true]) {
  const run = spawnSync(
    process.execPath,
    ['scripts/retention-demo.mjs', ...(apply ? ['--apply-demo'] : [])],
    { encoding: 'utf8', windowsHide: true },
  )
  assert.equal(run.status, 0, run.stderr)
  const result = JSON.parse(run.stdout)
  assert.ok(result.paths.some((path) => path.endsWith('/qa-retention-terminal')))
  assert.ok(result.paths.every((path) => !path.endsWith('/qa-retention-pending')))
  assert.equal((await root.child('qa-retention-terminal').get()).exists(), !apply)
  assert.equal((await root.child('qa-retention-pending').get()).exists(), true)
}
await root.child('qa-retention-pending').remove()
console.log('Retention dry-run and apply passed in demo emulator; pending requests retained.')
await app.delete()
