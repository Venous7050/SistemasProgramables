/*
 * PROYECTO: MotoSOS
 * MATERIA: Sistemas Programables
 * INTEGRANTES:
 * Alan Mauricio Martínez Coronado — 23240005
 * Emmanuel Alejandro García Silva — 23240007
 * Cristobal Guerrero Fernandez — 23240014
 * OBJETIVO: Verificar camera stream mediante pruebas automatizadas.
 */
// @vitest-environment node
import { createServer } from 'node:http'
import { EventEmitter } from 'node:events'
import { mkdtemp, writeFile, rm } from 'node:fs/promises'
import { tmpdir } from 'node:os'
import { join } from 'node:path'
import { afterEach, describe, expect, it, vi } from 'vitest'
import { createCameraHandler } from '../../server/camera-gateway.mjs'
import { serveCameraStream } from '../../server/camera-stream.mjs'
const { URL, fetch, TextDecoder, setTimeout } = globalThis

let close
afterEach(async () => {
  await close?.()
  close = undefined
})

describe('stream autenticado sin colas de video', () => {
  it('entrega secuencias nuevas, oculta duplicados y finaliza al detener la sesión', async () => {
    const folder = await mkdtemp(join(tmpdir(), 'motosos-stream-test-'))
    const envFile = join(folder, '.env')
    await writeFile(envFile, 'CAMERA_BASE_URL=http://fixture.local:8080\n')
    let sequence = 0,
      reads = 0
    const vision = {
      request: vi.fn(async (action) =>
        action === 'start'
          ? {}
          : {
              connected: true,
              sequence: Math.ceil(++reads / 2),
              jpeg: '/9j/2Q==',
              analysisSequence: 1,
              analysisJpeg: '/9j/2Q==',
              captureId: 'fixture',
            },
      ),
      release: vi.fn(async () => {}),
      close: vi.fn(),
    }
    const handler = createCameraHandler({
      envFile,
      vision,
      authorize: async (auth) => {
        if (!auth) throw Object.assign(new Error('sin sesión'), { code: 'unauthenticated' })
        return { uid: auth }
      },
    })
    const server = createServer(
      (request, response) =>
        void handler(request, response, new URL(request.url, 'http://fixture')),
    )
    await new Promise((resolve) => server.listen(0, '127.0.0.1', resolve))
    close = async () => {
      handler.close()
      server.closeAllConnections()
      await new Promise((resolve) => server.close(resolve))
      if (!folder.startsWith(join(tmpdir(), 'motosos-stream-test-')))
        throw new Error('Unsafe cleanup')
      await rm(folder, { recursive: true, force: true })
    }
    const base = `http://127.0.0.1:${server.address().port}`
    const headers = { Authorization: 'Bearer owner' }
    expect((await fetch(base + '/camera/v1/sessions', { method: 'POST' })).status).toBe(401)
    const session = await (
      await fetch(base + '/camera/v1/sessions', { method: 'POST', headers })
    ).json()
    expect(session.streamTransport).toBe('ndjson')
    expect(
      (
        await fetch(base + `/camera/v1/sessions/${session.id}/stream`, {
          headers: { Authorization: 'Bearer other' },
        })
      ).status,
    ).toBe(404)
    const response = await fetch(base + `/camera/v1/sessions/${session.id}/stream`, { headers })
    const reader = response.body.getReader()
    const decoder = new TextDecoder()
    const frames = []
    let buffer = ''
    while (frames.length < 3) {
      const chunk = await reader.read()
      buffer += decoder.decode(chunk.value, { stream: true })
      let index
      while ((index = buffer.indexOf('\n')) !== -1) {
        const frame = JSON.parse(buffer.slice(0, index))
        buffer = buffer.slice(index + 1)
        if (frame.jpeg) {
          expect(frame.sequence).toBeGreaterThan(sequence)
          sequence = frame.sequence
          frames.push(frame)
        }
      }
    }
    expect(frames.slice(1).every((frame) => !frame.analysisJpeg)).toBe(true)
    expect(
      (await fetch(base + `/camera/v1/sessions/${session.id}`, { method: 'DELETE', headers }))
        .status,
    ).toBe(200)
    while (!(await reader.read()).done) {
      /* drain the final bounded chunk */
    }
    expect(vision.release).toHaveBeenCalledOnce()
  })

  it('espera al cliente lento antes de solicitar otra imagen', async () => {
    const response = new EventEmitter()
    Object.assign(response, {
      writeHead: vi.fn(),
      end: vi.fn(),
      destroy: vi.fn(),
      write: vi.fn(() => {
        setTimeout(() => response.emit('close'), 40)
        return false
      }),
    })
    const readFrame = vi.fn(async () => ({ connected: true, sequence: 1, jpeg: 'fixture' }))
    await serveCameraStream({
      response,
      session: { expires: Date.now() + 20000 },
      readFrame,
      reauthorize: async () => {},
      maxDurationMs: 100,
    })
    expect(readFrame).toHaveBeenCalledOnce()
    expect(response.write).toHaveBeenCalledOnce()
  })
})
