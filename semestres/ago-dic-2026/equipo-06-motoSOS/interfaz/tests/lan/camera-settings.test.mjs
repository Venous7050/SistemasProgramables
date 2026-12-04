/*
 * PROYECTO: MotoSOS
 * MATERIA: Sistemas Programables
 * INTEGRANTES:
 * Alan Mauricio Martínez Coronado — 23240005
 * Emmanuel Alejandro García Silva — 23240007
 * Cristobal Guerrero Fernandez — 23240014
 * OBJETIVO: Verificar camera settings mediante pruebas automatizadas.
 */
// @vitest-environment node
import { mkdtemp, readFile, writeFile, rm } from 'node:fs/promises'
import { tmpdir } from 'node:os'
import { join, resolve, sep } from 'node:path'
import { afterEach, beforeEach, expect, it, vi } from 'vitest'
import {
  validateCameraOrigin,
  cameraSettingsRequest,
  probeCameraOrigin,
  cameraSettingsValues,
} from '../../server/camera-settings.mjs'
import { createCameraHandler } from '../../server/camera-gateway.mjs'
const { Response, URL } = globalThis
let directory, envFile
const values = {
  MOTOSOS_CAMERA_ALLOWED_HOSTS: '10.17.203.87',
  MOTOSOS_CAMERA_ALLOWED_PORTS: '8080',
}
beforeEach(async () => {
  directory = await mkdtemp(join(tmpdir(), 'motosos-camera-settings-'))
  envFile = join(directory, '.env')
  await writeFile(
    envFile,
    'CAMERA_BASE_URL=http://10.17.203.87:8080\nMOTOSOS_CAMERA_ALLOWED_HOSTS=10.17.203.87\nMOTOSOS_CAMERA_ALLOWED_PORTS=8080\nOTHER_PRIVATE_VALUE=preserved\n',
  )
})
afterEach(async () => {
  if (!resolve(directory).startsWith(resolve(tmpdir()) + sep + 'motosos-camera-settings-'))
    throw new Error('Unsafe cleanup')
  await rm(directory, { recursive: true, force: true })
})
it('acepta solo IP y puerto autorizados y rechaza servicios internos arbitrarios', () => {
  expect(validateCameraOrigin('10.17.203.87:8080', values)).toBe('http://10.17.203.87:8080')
  for (const value of [
    '127.0.0.1:8080',
    '169.254.169.254:8080',
    '10.17.203.88:8080',
    '10.17.203.87:22',
    'example.com:8080',
    'http://10.17.203.87:8080/video',
    'http://user:pass@10.17.203.87:8080',
    'http://10.17.203.87:8080?x=1',
  ])
    expect(() => validateCameraOrigin(value, values)).toThrow()
})
it('preserva comentarios y saltos de linea Windows al guardar la direccion', async () => {
  const original = await readFile(envFile, 'utf8')
  await writeFile(envFile, ('# Configuracion de camara\n' + original).replaceAll('\n', '\r\n'))
  await cameraSettingsRequest({
    envFile,
    actor: { uid: 'windows-admin' },
    method: 'PUT',
    pathname: '/camera/v1/config',
    request: {
      async *[Symbol.asyncIterator]() {
        yield JSON.stringify({ origin: '10.17.203.87:8080' })
      },
    },
    fetcher,
  })
  const saved = await readFile(envFile, 'utf8')
  expect(saved).toContain('# Configuracion de camara\nCAMERA_BASE_URL=')
  expect((await cameraSettingsValues(envFile, {})).CAMERA_BASE_URL).toBe('http://10.17.203.87:8080')
})
const fetcher = vi.fn(async (url) =>
  url.endsWith('/status.json')
    ? new Response(JSON.stringify({ curvals: {}, video_status: {}, video_connections: 0 }))
    : new Response(new Uint8Array([255, 216, 255, 217]), {
        headers: { 'Content-Type': 'image/jpeg' },
      }),
)
it('verifica IP Webcam antes de guardar y conserva otras variables privadas', async () => {
  const result = await cameraSettingsRequest({
    envFile,
    actor: { uid: 'admin' },
    method: 'PUT',
    pathname: '/camera/v1/config',
    request: {
      async *[Symbol.asyncIterator]() {
        yield JSON.stringify({ origin: '10.17.203.87:8080' })
      },
    },
    fetcher,
  })
  expect(result).toMatchObject({ saved: true, connected: true, snapshot: true })
  expect(await readFile(envFile, 'utf8')).toContain('OTHER_PRIVATE_VALUE=preserved')
})
it('no guarda direcciones si el destino no es IP Webcam o no entrega imagen', async () => {
  const before = await readFile(envFile, 'utf8')
  await expect(
    cameraSettingsRequest({
      envFile,
      actor: { uid: 'admin' },
      method: 'PUT',
      pathname: '/camera/v1/config',
      request: {
        async *[Symbol.asyncIterator]() {
          yield JSON.stringify({ origin: '10.17.203.87:8080' })
        },
      },
      fetcher: async () => new Response('{}'),
    }),
  ).rejects.toThrow()
  expect(await readFile(envFile, 'utf8')).toBe(before)
})
it('utiliza el video como respaldo si shot.jpg falla y rechaza redirecciones', async () => {
  const fetch = vi.fn(async (url, options) => {
    expect(options.redirect).toBe('error')
    if (url.endsWith('/status.json'))
      return new Response(JSON.stringify({ curvals: {}, video_status: {}, video_connections: 0 }))
    if (url.endsWith('/shot.jpg')) return new Response('Not found', { status: 404 })
    return new Response(new Uint8Array([45, 45, 255, 216, 1, 255, 217]), {
      headers: { 'Content-Type': 'multipart/x-mixed-replace' },
    })
  })
  expect(await probeCameraOrigin('http://10.17.203.87:8080', fetch)).toMatchObject({
    snapshot: false,
    video: true,
  })
})
it('el endpoint exige administrador antes de leer o cambiar la configuracion', async () => {
  const authorize = vi.fn(async (_token, _file, permission) => {
    expect(permission).toBe('admin')
    throw Object.assign(new Error('No permitido'), { code: 'permission-denied' })
  })
  const handler = createCameraHandler({ envFile, authorize, fetcher })
  const response = { writeHead: vi.fn(), end: vi.fn() }
  await handler(
    { method: 'GET', headers: { authorization: 'Bearer reader' } },
    response,
    new URL('http://localhost/camera/v1/config'),
  )
  expect(response.writeHead.mock.calls[0][0]).toBe(403)
})
