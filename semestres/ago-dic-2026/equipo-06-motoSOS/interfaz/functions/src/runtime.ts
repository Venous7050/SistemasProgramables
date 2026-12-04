/*
 * PROYECTO: MotoSOS
 * MATERIA: Sistemas Programables
 * INTEGRANTES:
 * Alan Mauricio Martínez Coronado — 23240005
 * Emmanuel Alejandro García Silva — 23240007
 * Cristobal Guerrero Fernandez — 23240014
 * OBJETIVO: Implementar runtime en el backend Firebase Functions.
 */
import { getApps, initializeApp } from 'firebase-admin/app'
import { getAuth } from 'firebase-admin/auth'
import { getDatabase } from 'firebase-admin/database'
import { getStorage } from 'firebase-admin/storage'
import { MotoSOSService } from './core/service.js'
import { ServiceError, type StorePort } from './core/ports.js'
import { localEvidenceStorage } from './core/local-evidence.js'

const app = getApps()[0] ?? initializeApp()
export const adminAuth = getAuth(app)
const db = getDatabase(app)
export const store: StorePort = {
  async get(path) {
    return (await db.ref(path).get()).val()
  },
  async set(path, value) {
    await db.ref(path).set(value)
  },
  async update(values) {
    await db.ref().update(values)
  },
  async transaction(path, change) {
    const result = await db.ref(path).transaction(change)
    return { committed: result.committed, value: result.snapshot.val() }
  },
}
export const service = new MotoSOSService(
  store,
  adminAuth,
  process.env.MOTOSOS_EVIDENCE_DIR
    ? localEvidenceStorage(process.env.MOTOSOS_EVIDENCE_DIR)
    : {
        async available() {
          if (!app.options.storageBucket) return false
          const [exists] = await getStorage(app).bucket().exists()
          return exists
        },
        async download(path, maxBytes) {
          if (!app.options.storageBucket)
            throw new ServiceError('unavailable', 'El almacenamiento no está configurado.')
          const file = getStorage(app).bucket().file(path)
          const [meta] = await file.getMetadata()
          if (Number(meta.size) > maxBytes || meta.contentType !== 'image/jpeg')
            throw new ServiceError(
              'failed-precondition',
              'La evidencia no cumple el formato o tamaño permitido.',
            )
          const [bytes] = await file.download()
          return bytes
        },
      },
)
