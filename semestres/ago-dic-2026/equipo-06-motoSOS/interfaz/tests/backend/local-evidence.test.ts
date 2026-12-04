/*
 * PROYECTO: MotoSOS
 * MATERIA: Sistemas Programables
 * INTEGRANTES:
 * Alan Mauricio Martínez Coronado — 23240005
 * Emmanuel Alejandro García Silva — 23240007
 * Cristobal Guerrero Fernandez — 23240014
 * OBJETIVO: Verificar local evidence mediante pruebas automatizadas.
 */
// @vitest-environment node
import { mkdtemp, mkdir, writeFile, rm, symlink } from 'node:fs/promises'
import { join, resolve, sep } from 'node:path'
import { tmpdir } from 'node:os'
import { afterEach, beforeEach, describe, expect, it } from 'vitest'
import { localEvidenceStorage } from '../../functions/src/core/local-evidence'
import { MotoSOSService } from '../../functions/src/core/service'
import { MemoryAuth, MemoryStore } from './memory'
let directory: string, privateRoot: string
beforeEach(async () => {
  directory = await mkdtemp(join(tmpdir(), 'motosos-evidence-'))
  privateRoot = join(directory, 'private')
  await mkdir(privateRoot)
})
afterEach(async () => {
  if (!resolve(directory).startsWith(resolve(tmpdir()) + sep + 'motosos-evidence-'))
    throw new Error('Unsafe test cleanup')
  await rm(directory, { recursive: true, force: true })
})
describe('fotografía privada local', () => {
  it('lee solo el JPEG de un evento y evita listar o exponer carpetas', async () => {
    const storage = localEvidenceStorage(privateRoot),
      bytes = Buffer.from([255, 216, 0, 255, 217])
    await writeFile(join(privateRoot, 'event.jpg'), bytes)
    expect(await storage.available()).toBe(true)
    expect(await storage.download('moto_sos/evidencias/event.jpg', 100)).toEqual(bytes)
    await expect(storage.download('moto_sos/evidencias/missing.jpg', 100)).rejects.toMatchObject({
      code: 'not-found',
    })
    for (const path of [
      '../secret.jpg',
      'moto_sos/evidencias/../../secret.jpg',
      'moto_sos/evidencias/event.png',
    ])
      await expect(storage.download(path, 100)).rejects.toMatchObject({ code: 'invalid-argument' })
  })
  it('rechaza archivos ajenos enlazados, formatos y tamaños incorrectos', async () => {
    const storage = localEvidenceStorage(privateRoot)
    const outside = join(directory, 'outside')
    await mkdir(outside)
    await symlink(
      outside,
      join(privateRoot, 'escaped.jpg'),
      process.platform === 'win32' ? 'junction' : 'dir',
    )
    await expect(storage.download('moto_sos/evidencias/escaped.jpg', 100)).rejects.toMatchObject({
      code: 'permission-denied',
    })
    await writeFile(join(privateRoot, 'bad.jpg'), 'plain text')
    await expect(storage.download('moto_sos/evidencias/bad.jpg', 100)).rejects.toMatchObject({
      code: 'failed-precondition',
    })
    await writeFile(join(privateRoot, 'big.jpg'), Buffer.alloc(101))
    await expect(storage.download('moto_sos/evidencias/big.jpg', 100)).rejects.toMatchObject({
      code: 'failed-precondition',
    })
  })
  it('conserva la autorización vigente antes de leer del disco y anuncia almacenamiento local', async () => {
    const auth = new MemoryAuth(),
      store = new MemoryStore(),
      storage = localEvidenceStorage(privateRoot),
      service = new MotoSOSService(store, auth, storage)
    const token = { uid: 'reader', motosos_reader: true, motosos_active: true }
    auth.users.set('reader', {
      uid: 'reader',
      disabled: false,
      customClaims: { motosos_reader: true, motosos_active: true },
    })
    await store.set('moto_sos/usuarios/reader', {
      activo: true,
      rol: 'usuario',
      permisos: { ver_camara: true },
    })
    await store.set('moto_sos/historico_accidentes/event', {
      foto_storage: { estado: 'GUARDADO', ruta: 'moto_sos/evidencias/event.jpg' },
    })
    await writeFile(join(privateRoot, 'event.jpg'), Buffer.from([255, 216, 255, 217]))
    expect(await service.evidence(token, 'event')).toHaveLength(4)
    expect((await service.getServiceStatus(token)).storage.detail).toMatch(/local/)
    await store.set('moto_sos/usuarios/reader/activo', false)
    await expect(service.evidence(token, 'event')).rejects.toMatchObject({
      code: 'permission-denied',
    })
  })
})
