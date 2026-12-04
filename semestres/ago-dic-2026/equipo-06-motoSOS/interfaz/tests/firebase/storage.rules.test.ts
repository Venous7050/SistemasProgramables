/*
 * PROYECTO: MotoSOS
 * MATERIA: Sistemas Programables
 * INTEGRANTES:
 * Alan Mauricio Martínez Coronado — 23240005
 * Emmanuel Alejandro García Silva — 23240007
 * Cristobal Guerrero Fernandez — 23240014
 * OBJETIVO: Verificar storage rules mediante pruebas automatizadas.
 */
// @vitest-environment node
import { readFileSync } from 'node:fs'
import {
  initializeTestEnvironment,
  assertFails,
  type RulesTestEnvironment,
} from '@firebase/rules-unit-testing'
import { getBytes, ref, uploadBytes } from 'firebase/storage'
import { afterAll, beforeAll, describe, it } from 'vitest'
describe.skipIf(!process.env.FIREBASE_STORAGE_EMULATOR_HOST)('Storage privado por gateway', () => {
  let environment: RulesTestEnvironment
  beforeAll(async () => {
    environment = await initializeTestEnvironment({
      projectId: 'demo-motosos-storage',
      storage: { host: '127.0.0.1', port: 19199, rules: readFileSync('storage.rules', 'utf8') },
    })
    await environment.withSecurityRulesDisabled(async (context) => {
      await uploadBytes(
        ref(context.storage(), 'moto_sos/evidencias/test.jpg'),
        new Uint8Array([1, 2, 3]),
        { contentType: 'image/jpeg' },
      )
    })
  })
  afterAll(async () => environment?.cleanup())
  it('deniega lectura directa incluso con claims antiguos de administrador o lector', async () => {
    for (const context of [
      environment.unauthenticatedContext(),
      environment.authenticatedContext('reader', { motosos_active: true, motosos_reader: true }),
      environment.authenticatedContext('old-admin', {
        motosos_active: true,
        motosos_admin: true,
        motosos_reader: true,
      }),
    ])
      await assertFails(getBytes(ref(context.storage(), 'moto_sos/evidencias/test.jpg')))
  })
  it('no permite subir archivos desde un cliente privilegiado', async () => {
    await assertFails(
      uploadBytes(
        ref(
          environment.authenticatedContext('admin', { motosos_admin: true }).storage(),
          'moto_sos/evidencias/injected.jpg',
        ),
        new Uint8Array([1]),
      ),
    )
  })
})
