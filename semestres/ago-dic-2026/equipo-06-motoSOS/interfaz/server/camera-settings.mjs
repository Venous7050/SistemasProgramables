/*
 * PROYECTO: MotoSOS
 * MATERIA: Sistemas Programables
 * INTEGRANTES:
 * Alan Mauricio Martínez Coronado — 23240005
 * Emmanuel Alejandro García Silva — 23240007
 * Cristobal Guerrero Fernandez — 23240014
 * OBJETIVO: Implementar el servicio local camera settings del gateway web.
 */
import { isIP } from 'node:net'
import { readFile, rename, writeFile } from 'node:fs/promises'
import { randomUUID } from 'node:crypto'
import { parseEnv } from 'node:util'

const fail = (message, code = 'invalid-argument') => Object.assign(new Error(message), { code })
export async function cameraSettingsValues(envFile, environment = process.env) {
  return { ...parseEnv((await readFile(envFile, 'utf8')).replace(/\r\n?/g, '\n')), ...environment }
}
export function validateCameraOrigin(input, values) {
  if (typeof input !== 'string' || input.length > 200)
    throw fail('Introduce una dirección IPv4 y un puerto válidos.')
  let url
  try {
    url = new URL(input.includes('://') ? input : `http://${input}`)
  } catch {
    throw fail('La dirección no es válida.')
  }
  const ip = url.hostname,
    parts = ip.split('.').map(Number)
  const privateIP =
    isIP(ip) === 4 &&
    (parts[0] === 10 ||
      (parts[0] === 172 && parts[1] >= 16 && parts[1] <= 31) ||
      (parts[0] === 192 && parts[1] === 168))
  const hosts = (values.MOTOSOS_CAMERA_ALLOWED_HOSTS || '').split(',').map((value) => value.trim())
  const ports = (values.MOTOSOS_CAMERA_ALLOWED_PORTS || '8080').split(',').map(Number)
  const port = Number(url.port || 80)
  if (
    url.protocol !== 'http:' ||
    !privateIP ||
    !hosts.includes(ip) ||
    !ports.includes(port) ||
    !Number.isInteger(port) ||
    port < 1 ||
    port > 65535 ||
    url.pathname !== '/' ||
    url.username ||
    url.password ||
    url.search ||
    url.hash
  )
    throw fail(
      'Destino no autorizado. Usa una IP y un puerto incluidos en la configuración local del servidor.',
    )
  return url.origin
}
async function boundedBody(response, limit) {
  if (!response.ok || !response.body)
    throw fail('IP Webcam no respondió correctamente.', 'unavailable')
  const reader = response.body.getReader(),
    chunks = []
  let size = 0
  try {
    while (true) {
      const value = await reader.read()
      if (value.done) break
      size += value.value.length
      if (size > limit) throw fail('La respuesta supera el límite permitido.', 'unavailable')
      chunks.push(value.value)
    }
  } finally {
    await reader.cancel().catch(() => {})
  }
  return Buffer.concat(chunks)
}
async function videoJPEG(origin, fetcher) {
  const response = await fetcher(origin + '/video', {
    redirect: 'error',
    signal: AbortSignal.timeout(6000),
  })
  if (
    !response.ok ||
    !/multipart|image\/jpeg/i.test(response.headers.get('Content-Type') || '') ||
    !response.body
  )
    throw fail('No se recibió video MJPEG.', 'unavailable')
  const reader = response.body.getReader()
  let bytes = Buffer.alloc(0)
  try {
    while (bytes.length <= 9_000_000) {
      const chunk = await reader.read()
      if (chunk.done) break
      bytes = Buffer.concat([bytes, chunk.value])
      const start = bytes.indexOf(Buffer.from([255, 216]))
      const end = start < 0 ? -1 : bytes.indexOf(Buffer.from([255, 217]), start + 2)
      if (end >= 0) return true
    }
  } finally {
    await reader.cancel().catch(() => {})
  }
  throw fail('No se recibió un fotograma válido.', 'unavailable')
}
export async function probeCameraOrigin(origin, fetcher = fetch) {
  const status = await fetcher(origin + '/status.json', {
    redirect: 'error',
    signal: AbortSignal.timeout(4000),
  })
  const info = JSON.parse((await boundedBody(status, 65536)).toString('utf8'))
  if (!info.curvals || !info.video_status || !Object.hasOwn(info, 'video_connections'))
    throw fail('El destino no se identifica como IP Webcam.', 'unavailable')
  let snapshot = false
  try {
    const response = await fetcher(origin + '/shot.jpg', {
      redirect: 'error',
      signal: AbortSignal.timeout(6000),
    })
    if (response.headers.get('Content-Type')?.toLowerCase().startsWith('image/jpeg')) {
      const bytes = await boundedBody(response, 9_000_000)
      snapshot =
        bytes.length >= 4 &&
        bytes[0] === 255 &&
        bytes[1] === 216 &&
        bytes.at(-2) === 255 &&
        bytes.at(-1) === 217
    } else await response.body?.cancel()
  } catch {
    /* Respaldo MJPEG permitido. */
  }
  const video = snapshot ? null : await videoJPEG(origin, fetcher)
  if (!snapshot && !video) throw fail('La cámara no entregó imagen.', 'unavailable')
  return { connected: true, snapshot, video, checkedAt: Date.now() }
}
const updates = new Set(),
  attempts = new Map()
export async function cameraSettingsRequest({
  envFile,
  actor,
  method,
  pathname,
  request,
  fetcher = fetch,
}) {
  const values = await cameraSettingsValues(envFile)
  if (method === 'GET')
    return {
      origin: values.CAMERA_BASE_URL || '',
      allowedHosts: (values.MOTOSOS_CAMERA_ALLOWED_HOSTS || '').split(',').filter(Boolean),
      allowedPorts: (values.MOTOSOS_CAMERA_ALLOWED_PORTS || '8080').split(',').map(Number),
    }
  const key = `${envFile}:${actor.uid}`
  if (Date.now() - (attempts.get(key) || 0) < 2000 || updates.has(envFile))
    throw fail('Espera a que termine la comprobación anterior.', 'resource-exhausted')
  attempts.set(key, Date.now())
  let raw = ''
  for await (const chunk of request) {
    raw += chunk
    if (Buffer.byteLength(raw) > 1024) throw fail('Solicitud demasiado grande.')
  }
  let input
  try {
    input = JSON.parse(raw)
  } catch {
    throw fail('Se requiere una dirección de cámara válida.')
  }
  const origin = validateCameraOrigin(input.origin, values)
  updates.add(envFile)
  try {
    const probe = await probeCameraOrigin(origin, fetcher)
    if (pathname.endsWith('/probe')) return { origin, ...probe }
    const content = (await readFile(envFile, 'utf8')).replace(/\r\n?/g, '\n'),
      line = `CAMERA_BASE_URL=${origin}`
    const updated = /^[ \t]*CAMERA_BASE_URL[ \t]*=.*$/m.test(content)
      ? content.replace(/^[ \t]*CAMERA_BASE_URL[ \t]*=.*$/m, line)
      : content.trimEnd() + '\n' + line + '\n'
    const temporary = envFile + '.' + randomUUID() + '.tmp'
    await writeFile(temporary, updated, { mode: 0o600 })
    await rename(temporary, envFile)
    return { origin, saved: true, ...probe }
  } finally {
    updates.delete(envFile)
  }
}
