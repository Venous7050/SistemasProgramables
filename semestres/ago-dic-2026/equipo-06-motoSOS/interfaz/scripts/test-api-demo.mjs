/*
 * PROYECTO: MotoSOS
 * MATERIA: Sistemas Programables
 * INTEGRANTES:
 * Alan Mauricio Martínez Coronado — 23240005
 * Emmanuel Alejandro García Silva — 23240007
 * Cristobal Guerrero Fernandez — 23240014
 * OBJETIVO: Verificar api demo mediante pruebas automatizadas.
 */
import assert from 'node:assert/strict'
import { randomUUID } from 'node:crypto'
import { createRequire } from 'node:module'
import { writeFile, mkdir } from 'node:fs/promises'
import { emulatorEnvironment, demoProject } from './demo-environment.mjs'
Object.assign(process.env, emulatorEnvironment)
const require = createRequire(new URL('../functions/package.json', import.meta.url))
const { initializeApp } = require('firebase-admin/app'),
  { getDatabase } = require('firebase-admin/database'),
  { getStorage } = require('firebase-admin/storage')
const app = initializeApp(JSON.parse(emulatorEnvironment.FIREBASE_CONFIG)),
  db = getDatabase(app)
async function login(uid) {
  const response = await fetch(
    'http://127.0.0.1:19099/identitytoolkit.googleapis.com/v1/accounts:signInWithPassword?key=demo-public-key',
    {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({
        email: `${uid}@example.invalid`,
        password: 'Demo-only-2026!',
        returnSecureToken: true,
      }),
    },
  )
  const body = await response.json()
  assert.ok(body.idToken)
  return body.idToken
}
const admin = await login('qa-admin'),
  limited = await login('qa-limited'),
  checks = []
async function call(name, token, data = {}) {
  return fetch(`http://127.0.0.1:15002/api/${name}`, {
    method: 'POST',
    headers: {
      'Content-Type': 'application/json',
      ...(token ? { Authorization: `Bearer ${token}` } : {}),
    },
    body: JSON.stringify(data),
  })
}
async function check(name, work) {
  await work()
  checks.push({ name, passed: true })
}
await check('HTTP no autenticado y reader no administrador', async () => {
  assert.equal((await call('listUsers')).status, 401)
  assert.equal((await call('listUsers', limited)).status, 403)
})
await check('health autenticado de solo lectura', async () => {
  const r = await call('getServiceStatus', admin)
  assert.equal(r.status, 200)
  const body = await r.json()
  assert.equal(body.data.authenticated, true)
  assert.equal(body.data.projections, true)
  assert.equal(r.headers.get('Cache-Control'), 'private, no-store')
})
await check('callable con protocolo POST real', async () => {
  const r = await fetch(`http://127.0.0.1:15001/${demoProject}/us-central1/getServiceStatus`, {
    method: 'POST',
    headers: { Authorization: `Bearer ${admin}`, 'Content-Type': 'application/json' },
    body: JSON.stringify({ data: {} }),
  })
  const body = await r.json()
  assert.equal(r.status, 200, JSON.stringify(body))
  assert.equal(body.result.authenticated, true)
})
await check('creación idempotente, paginación y actualización', async () => {
  const input = {
    operationId: randomUUID(),
    name: 'Integración local',
    email: `qa-${randomUUID()}@example.invalid`,
    role: 'usuario',
    active: true,
    permissions: { ver_telemetria: true },
  }
  const first = await call('createUser', admin, input)
  assert.equal(first.status, 200, await first.clone().text())
  const { data } = await first.json()
  const again = await call('createUser', admin, input)
  assert.equal((await again.json()).data.uid, data.uid)
  const list = await call('listUsers', admin, { pageSize: 1 })
  const page = (await list.json()).data
  assert.equal(page.users.length, 1)
  assert.ok(page.nextPageToken)
  assert.equal(
    (
      await call('updateUserAccess', admin, {
        operationId: randomUUID(),
        uid: data.uid,
        role: 'usuario',
        active: false,
        permissions: {},
      })
    ).status,
    200,
  )
  assert.equal((await db.ref(`moto_sos/usuarios/${data.uid}/activo`).get()).val(), false)
})
await check('admisión aislada, UUID inmutable y vencimiento', async () => {
  const id = randomUUID(),
    input = { command: 'buzzer', value: 'ON', idempotencyKey: id }
  assert.equal((await call('sendDeviceCommand', admin, input)).status, 200)
  assert.equal((await call('sendDeviceCommand', admin, input)).status, 200)
  assert.equal((await call('sendDeviceCommand', admin, { ...input, value: 'OFF' })).status, 409)
  await db.ref(`moto_sos/solicitudes_comando/qa-admin/${id}/expira_en`).set(Date.now() - 1000)
  assert.equal((await call('sendDeviceCommand', admin, input)).status, 408)
})
await check('evidencia privada y revocación con token anterior', async () => {
  const id = 'qa-evidence',
    path = `moto_sos/evidencias/${id}.jpg`
  await getStorage(app)
    .bucket()
    .file(path)
    .save(Buffer.from([255, 216, 255, 217]), { metadata: { contentType: 'image/jpeg' } })
  await db.ref(`moto_sos/historico_accidentes/${id}`).set({
    timestamp: Date.now(),
    tipo: 'SIMULACRO',
    foto_storage: { estado: 'GUARDADO', ruta: path },
  })
  const url = `http://127.0.0.1:15002/evidence/${id}`
  assert.equal((await fetch(url)).status, 401)
  assert.equal((await fetch(url, { headers: { Authorization: `Bearer ${limited}` } })).status, 403)
  const allowed = await fetch(url, { headers: { Authorization: `Bearer ${admin}` } })
  assert.equal(allowed.status, 200)
  assert.equal(allowed.headers.get('Cache-Control'), 'private, no-store')
  await db.ref('moto_sos/usuarios/qa-admin/rol').set('usuario')
  try {
    assert.equal((await call('listUsers', admin)).status, 403)
    assert.equal((await fetch(url, { headers: { Authorization: `Bearer ${admin}` } })).status, 200)
    await db.ref('moto_sos/usuarios/qa-admin/activo').set(false)
    assert.equal((await fetch(url, { headers: { Authorization: `Bearer ${admin}` } })).status, 403)
  } finally {
    await db.ref('moto_sos/usuarios/qa-admin').update({ rol: 'admin', activo: true })
  }
})
await mkdir('.tools/correcciones', { recursive: true })
await writeFile(
  '.tools/correcciones/api-results.json',
  JSON.stringify({ project: demoProject, checkedAt: new Date().toISOString(), checks }, null, 2),
)
console.log(
  `${checks.length} integration groups passed against demo emulators. No MQTT connection.`,
)
await app.delete()
