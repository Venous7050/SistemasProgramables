/*
 * PROYECTO: MotoSOS
 * MATERIA: Sistemas Programables
 * INTEGRANTES:
 * Alan Mauricio Martínez Coronado — 23240005
 * Emmanuel Alejandro García Silva — 23240007
 * Cristobal Guerrero Fernandez — 23240014
 * OBJETIVO: Verificar camera mediante pruebas automatizadas.
 */
// @vitest-environment node
import { mkdtemp, writeFile, rm } from 'node:fs/promises'
import { tmpdir } from 'node:os'
import { join, resolve, sep } from 'node:path'
import { Buffer } from 'node:buffer'
import { URL } from 'node:url'
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'
import {
  cameraConfig,
  createCameraHandler,
  fetchCameraSnapshot,
} from '../../server/camera-gateway.mjs'
import { createLocalGatewayMiddleware } from '../../server/local-gateway-middleware.mjs'
const { Response } = globalThis

let directory, envFile
beforeEach(async () => {
  directory = await mkdtemp(join(tmpdir(), 'motosos-camera-test-'))
  envFile = join(directory, '.env')
  await writeFile(envFile, 'CAMERA_BASE_URL=http://camera-a.local:8080\n')
})
afterEach(async () => {
  if (!resolve(directory).startsWith(resolve(tmpdir()) + sep + 'motosos-camera-test-'))
    throw new Error('Unsafe cleanup')
  await rm(directory, { recursive: true, force: true })
})
const jpeg = () =>
  new Response(new Uint8Array([255, 216, 255, 217]), { headers: { 'Content-Type': 'image/jpeg' } })
function response() {
  return {
    status: 0,
    headers: {},
    body: '',
    writeHead(status, headers) {
      this.status = status
      this.headers = headers
    },
    end(body) {
      this.body = body
    },
  }
}
const invoke = async (handler, path, auth = 'Bearer fixture', method = 'GET') => {
  const result = response()
  await handler(
    { method, headers: { authorization: auth } },
    result,
    new URL(path, 'https://fixture.local'),
  )
  return result
}

describe('camara centralizada tras HTTPS', () => {
  it('relee la dirección y no devuelve URLs LAN al navegador', async () => {
    const fetcher = vi.fn(async () => jpeg())
    const handler = createCameraHandler({ envFile, authorize: async () => {}, fetcher })
    const status = await invoke(handler, '/camera/v1/capabilities')
    expect(JSON.parse(status.body)).toMatchObject({ connected: true, livePreview: true })
    expect(status.body).not.toContain('camera-a.local')
    await writeFile(envFile, 'CAMERA_BASE_URL=http://camera-b.local:8080\n')
    const image = await invoke(handler, '/camera/v1/snapshot')
    expect(fetcher.mock.calls.at(-1)[0].href).toBe('http://camera-b.local:8080/shot.jpg')
    expect(image.status).toBe(200)
    expect(Buffer.isBuffer(image.body)).toBe(true)
    expect(image.headers['Cache-Control']).toBe('private, no-store')
  })
  it('autentica antes de leer la camara y bloquea permisos revocados', async () => {
    const fetcher = vi.fn()
    const authorize = vi.fn(async () => {
      throw Object.assign(new Error('sin permiso'), { code: 'permission-denied' })
    })
    const handler = createCameraHandler({ envFile, authorize, fetcher })
    expect((await invoke(handler, '/camera/v1/snapshot')).status).toBe(403)
    expect(fetcher).not.toHaveBeenCalled()
    const productionAuth = createCameraHandler({ envFile, fetcher })
    expect((await invoke(productionAuth, '/camera/v1/snapshot', '')).status).toBe(401)
  })
  it('se recupera tras un timeout sin conservar fotogramas viejos', async () => {
    const fetcher = vi
      .fn()
      .mockRejectedValueOnce(new Error('timeout'))
      .mockImplementation(async () => jpeg())
    const handler = createCameraHandler({ envFile, authorize: async () => {}, fetcher })
    const offline = await invoke(handler, '/camera/v1/capabilities')
    expect(JSON.parse(offline.body).connected).toBe(false)
    expect((await invoke(handler, '/camera/v1/snapshot')).status).toBe(200)
  })
  it('rechaza respuesta HTML, JPEG truncado y origen con credenciales', async () => {
    await expect(
      fetchCameraSnapshot(
        new URL('http://camera.local/shot.jpg'),
        async () => new Response('<html/>'),
      ),
    ).rejects.toThrow()
    await expect(
      fetchCameraSnapshot(
        new URL('http://camera.local/shot.jpg'),
        async () =>
          new Response(new Uint8Array([255, 216]), { headers: { 'Content-Type': 'image/jpeg' } }),
      ),
    ).rejects.toThrow()
    await writeFile(envFile, 'CAMERA_BASE_URL=http://user:secret@camera.local:8080\n')
    await expect(cameraConfig(envFile, {})).rejects.toThrow()
  })
  it('permite capturar y guardar una fotografía manual autenticada en evidencias', async () => {
    const fetcher = vi.fn(async () => jpeg())
    const vision = {
      request: vi.fn(async () => ({ jpeg: '/9j/2Q==', analysis: { estado: 'OK', objetos: [] } })),
      retire: vi.fn(),
    }
    const persist = vi.fn(async () => {})
    const handler = createCameraHandler({
      envFile,
      authorize: async () => {},
      fetcher,
      vision,
      persist,
    })
    const captured = await invoke(handler, '/camera/v1/capture', 'Bearer fixture', 'POST')
    expect(captured.status).toBe(200)
    const body = JSON.parse(captured.body)
    expect(body.status).toBe('CAPTURED')
    expect(body.id).toMatch(/^manual_\d+_/)
    expect(body.ruta).toBe(`moto_sos/evidencias/${body.id}.jpg`)
    expect(vision.request).toHaveBeenCalledWith('capture', expect.any(Object))
    expect(persist).toHaveBeenCalledWith(
      expect.objectContaining({ analisis_ia: { estado: 'OK', objetos: [] } }),
      undefined,
    )
  })
  it('comparte un motor, limita la sesión al propietario y libera el último consumidor', async () => {
    const vision = {
      request: vi.fn(async () => ({ connected: true, yolo: 'ACTIVO' })),
      release: vi.fn(async () => {}),
    }
    const handler = createCameraHandler({
      envFile,
      authorize: async (auth) => ({ uid: auth }),
      vision,
    })
    const first = JSON.parse(
      (await invoke(handler, '/camera/v1/sessions', 'Bearer first', 'POST')).body,
    ).id
    const second = JSON.parse(
      (await invoke(handler, '/camera/v1/sessions', 'Bearer second', 'POST')).body,
    ).id
    expect(
      (await invoke(handler, `/camera/v1/sessions/${first}/frame`, 'Bearer second')).status,
    ).toBe(404)
    expect(
      (await invoke(handler, `/camera/v1/sessions/${first}/frame`, 'Bearer first')).status,
    ).toBe(200)
    await invoke(handler, `/camera/v1/sessions/${first}`, 'Bearer first', 'DELETE')
    expect(vision.release).not.toHaveBeenCalled()
    await invoke(handler, `/camera/v1/sessions/${second}`, 'Bearer second', 'DELETE')
    expect(vision.release).toHaveBeenCalledTimes(1)
  })
  it('no confirma una captura si falla su registro privado', async () => {
    const vision = {
      request: vi.fn(async () => ({ jpeg: '/9j/2Q==', analysis: { estado: 'OK' } })),
      retire: vi.fn(),
    }
    const handler = createCameraHandler({
      envFile,
      authorize: async () => ({}),
      vision,
      persist: async () => {
        throw new Error('RTDB unavailable')
      },
    })
    expect((await invoke(handler, '/camera/v1/capture', 'Bearer fixture', 'POST')).status).toBe(503)
  })
  it('rechaza sesiones sin autenticación antes de arrancar Python', async () => {
    const vision = { request: vi.fn(), retire: vi.fn() }
    const handler = createCameraHandler({ envFile, vision })
    expect((await invoke(handler, '/camera/v1/sessions', '', 'POST')).status).toBe(401)
    expect(vision.request).not.toHaveBeenCalled()
  })
  it('vence una sesión abandonada y detiene el motor', async () => {
    vi.useFakeTimers()
    try {
      const vision = { request: vi.fn(async () => ({})), release: vi.fn(async () => {}) }
      const handler = createCameraHandler({
        envFile,
        authorize: async () => ({ uid: 'owner' }),
        vision,
      })
      const session = JSON.parse(
        (await invoke(handler, '/camera/v1/sessions', 'Bearer fixture', 'POST')).body,
      )
      await vi.advanceTimersByTimeAsync(25000)
      expect(vision.release).toHaveBeenCalledTimes(1)
      expect((await invoke(handler, `/camera/v1/sessions/${session.id}/frame`)).status).toBe(404)
    } finally {
      vi.useRealTimers()
    }
  })
  it('rechaza orígenes externos no autorizados en el middleware local antes de procesar API o cámara', async () => {
    const middleware = createLocalGatewayMiddleware({ envFile })
    const blockedApi = response()
    await middleware(
      {
        url: '/api/getServiceStatus',
        method: 'POST',
        headers: { host: '127.0.0.1:5173', origin: 'https://sitio-externo.invalid' },
        [Symbol.asyncIterator]: async function* () {},
      },
      blockedApi,
    )
    expect(blockedApi.status).toBe(403)
    expect(JSON.parse(blockedApi.body).error.code).toBe('permission-denied')

    const blockedCamera = response()
    await middleware(
      {
        url: '/camera/v1/snapshot',
        method: 'GET',
        headers: { host: '127.0.0.1:5173', origin: 'https://sitio-externo.invalid' },
      },
      blockedCamera,
    )
    expect(blockedCamera.status).toBe(403)
  })
})
