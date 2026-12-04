/*
 * PROYECTO: MotoSOS
 * MATERIA: Sistemas Programables
 * INTEGRANTES:
 * Alan Mauricio Martínez Coronado — 23240005
 * Emmanuel Alejandro García Silva — 23240007
 * Cristobal Guerrero Fernandez — 23240014
 * OBJETIVO: Verificar gateway mediante pruebas automatizadas.
 */
// @vitest-environment node
import { beforeAll, afterAll, describe, expect, it } from 'vitest'
import { mkdtemp, mkdir, writeFile, rm } from 'node:fs/promises'
import { existsSync } from 'node:fs'
import { join, resolve, sep } from 'node:path'
import { tmpdir } from 'node:os'
import { spawnSync } from 'node:child_process'
import { createServer } from 'node:http'
import { request as httpsRequest } from 'node:https'
import { Buffer } from 'node:buffer'
import process from 'node:process'
import { URL } from 'node:url'
import { createLanServer } from '../../server/lan-gateway.mjs'
import { createCameraHandler } from '../../server/camera-gateway.mjs'
const { Response } = globalThis
let temporary,
  gateway,
  backend,
  origin,
  upstreamRequests = 0
function request(path, { method = 'GET', headers = {}, body, host } = {}) {
  return new Promise((resolveRequest, reject) => {
    const outgoing = httpsRequest(
      new URL(path, origin),
      {
        method,
        agent: false,
        // Only the isolated fixture uses a self-signed cert. The application never disables verification.
        rejectUnauthorized: false,
        headers: { ...(host ? { Host: host } : {}), ...headers },
      },
      (incoming) => {
        const chunks = []
        incoming.on('data', (chunk) => chunks.push(chunk))
        incoming.on('end', () =>
          resolveRequest({
            status: incoming.statusCode,
            headers: incoming.headers,
            body: Buffer.concat(chunks).toString(),
          }),
        )
        incoming.on('error', reject)
      },
    )
    outgoing.on('error', reject)
    outgoing.end(body)
  })
}
beforeAll(async () => {
  temporary = await mkdtemp(join(tmpdir(), 'motosos-lan-test-'))
  const dist = join(temporary, 'dist'),
    cert = join(temporary, 'test.pem'),
    key = join(temporary, 'test-key.pem')
  await mkdir(join(dist, 'assets'), { recursive: true })
  await writeFile(
    join(dist, 'lan-build.json'),
    JSON.stringify({ target: 'lan', adminApi: 'same-origin' }),
  )
  await writeFile(join(dist, 'index.html'), '<html><h1>LAN test shell</h1></html>')
  await writeFile(join(dist, 'sw.js'), '/* worker fixture */')
  await writeFile(join(dist, 'assets', 'app-abc123.js'), '/* hashed asset fixture */')
  await writeFile(join(dist, '.env'), 'private-fixture-must-not-be-served')
  await writeFile(join(dist, 'assets', 'app-abc123.js.map'), 'private-map')
  const openssl =
    process.env.OPENSSL_BIN ||
    (process.platform === 'win32' && existsSync('C:/Program Files/Git/usr/bin/openssl.exe')
      ? 'C:/Program Files/Git/usr/bin/openssl.exe'
      : 'openssl')
  const generated = spawnSync(
    openssl,
    [
      'req',
      '-x509',
      '-newkey',
      'rsa:2048',
      '-nodes',
      '-keyout',
      key,
      '-out',
      cert,
      '-days',
      '1',
      '-subj',
      '/CN=motosos-lan-test',
      '-addext',
      'subjectAltName=IP:127.0.0.1',
    ],
    { encoding: 'utf8', windowsHide: true },
  )
  if (generated.status !== 0)
    throw new Error(
      `OpenSSL is required for the isolated TLS fixture: ${generated.error?.message ?? generated.stderr}`,
    )
  backend = createServer((incoming, response) => {
    upstreamRequests++
    if (incoming.url.startsWith('/evidence/')) {
      response.writeHead(404, { 'Content-Type': 'application/json' })
      response.end('{"error":{"code":"not-found"}}')
      return
    }
    response.writeHead(incoming.headers.authorization === 'Bearer demo-fixture-token' ? 200 : 401, {
      'Content-Type': 'application/json',
    })
    response.end(
      JSON.stringify({
        received: incoming.headers.authorization ?? null,
        origin: incoming.headers.origin ?? null,
      }),
    )
  })
  await new Promise((resolveListening) => backend.listen(0, '127.0.0.1', resolveListening))
  const config = {
    host: '127.0.0.1',
    port: 0,
    origin: 'https://127.0.0.1',
    target: new URL(`http://127.0.0.1:${backend.address().port}`),
    dist,
    cert,
    key,
    cameraHandler: createCameraHandler({
      envFile: join(temporary, '.env.camera'),
      authorize: async (header) => {
        if (header !== 'Bearer demo-fixture-token')
          throw Object.assign(new Error('login requerido'), { code: 'unauthenticated' })
      },
      fetcher: async () =>
        new Response(new Uint8Array([255, 216, 255, 217]), {
          headers: { 'Content-Type': 'image/jpeg' },
        }),
    }),
  }
  await writeFile(
    join(temporary, '.env.camera'),
    'CAMERA_BASE_URL=http://camera-fixture.local:8080\n',
  )
  gateway = await createLanServer(config)
  await new Promise((resolveListening) => gateway.listen(0, '127.0.0.1', resolveListening))
  origin = config.origin = `https://127.0.0.1:${gateway.address().port}`
}, 20000)
afterAll(async () => {
  for (const server of [gateway, backend])
    if (server?.listening) {
      server.closeAllConnections()
      await new Promise((resolveClose) => server.close(resolveClose))
    }
  if (temporary) {
    if (!resolve(temporary).startsWith(resolve(tmpdir()) + sep + 'motosos-lan-test-'))
      throw new Error('Unsafe test cleanup')
    await rm(temporary, { recursive: true, force: true })
  }
})
describe('gateway LAN HTTPS', () => {
  it('transporta fotogramas por HTTPS autenticado sin exponer la dirección del teléfono', async () => {
    expect((await request('/camera/v1/snapshot')).status).toBe(401)
    const result = await request('/camera/v1/snapshot', {
      headers: { Authorization: 'Bearer demo-fixture-token' },
    })
    expect(result.status).toBe(200)
    expect(result.headers['content-type']).toBe('image/jpeg')
    expect(result.headers['cache-control']).toBe('private, no-store')
    expect((await request('/camera/v1/snapshot?url=http://another.local')).status).toBe(404)
  })
  it('sirve shell y rutas SPA con cabeceras reales, y cachea solo assets con hash', async () => {
    const shell = await request('/dashboard')
    expect(shell.status).toBe(200)
    expect(shell.body).toContain('LAN test shell')
    expect(shell.headers['cache-control']).toBe('no-cache')
    expect(shell.headers['content-security-policy']).toContain("frame-ancestors 'none'")
    expect((await request('/assets/app-abc123.js')).headers['cache-control']).toContain('immutable')
    expect((await request('/sw.js')).headers['cache-control']).toBe('no-store')
    expect((await request('/dashboard', { method: 'HEAD' })).body).toBe('')
  })
  it('no publica .env, sourcemaps, archivos privados ni carpetas del servidor', async () => {
    for (const path of [
      '/.env',
      '/assets/app-abc123.js.map',
      '/lan-build.json',
      '/server/admin-server.mjs',
      '/%2eenv',
    ]) {
      const result = await request(path)
      expect(result.status, path).toBe(404)
      expect(result.body).not.toContain('private-fixture')
    }
  })
  it('proxy de API autenticada sin caché, sin sustituir errores por el shell', async () => {
    expect(
      (await request('/api/getServiceStatus', { method: 'POST', headers: { Origin: origin } }))
        .status,
    ).toBe(401)
    const allowed = await request('/api/getServiceStatus', {
      method: 'POST',
      headers: { Origin: origin, Authorization: 'Bearer demo-fixture-token' },
      body: '{}',
    })
    expect(allowed.status).toBe(200)
    expect(JSON.parse(allowed.body).received).toBe('Bearer demo-fixture-token')
    expect(allowed.headers['cache-control']).toBe('private, no-store')
    expect((await request('/evidence/missing')).status).toBe(404)
    expect((await request('/api')).headers['content-type']).toBe('application/json')
  })
  it('rechaza origen/Host ajenos y solicitudes privadas grandes antes del backend', async () => {
    const before = upstreamRequests
    expect(
      (
        await request('/api/getServiceStatus', {
          method: 'POST',
          headers: { Origin: 'https://other.invalid' },
        })
      ).status,
    ).toBe(403)
    expect((await request('/dashboard', { host: 'other.invalid' })).status).toBe(421)
    expect(
      (await request('/api/getServiceStatus', { method: 'POST', body: 'x'.repeat(128 * 1024 + 1) }))
        .status,
    ).toBe(413)
    expect(upstreamRequests).toBe(before)
  })
  it('ante caída del backend devuelve no disponible y nunca una aceptación ficticia', async () => {
    backend.closeAllConnections()
    await new Promise((resolveClose) => backend.close(resolveClose))
    const unavailable = await request('/api/getServiceStatus', { method: 'POST' })
    expect(unavailable.status).toBe(503)
    expect(JSON.parse(unavailable.body).error.code).toBe('unavailable')
  })
})
