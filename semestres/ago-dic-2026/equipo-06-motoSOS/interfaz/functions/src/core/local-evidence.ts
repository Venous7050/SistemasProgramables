/*
 * PROYECTO: MotoSOS
 * MATERIA: Sistemas Programables
 * INTEGRANTES:
 * Alan Mauricio Martínez Coronado — 23240005
 * Emmanuel Alejandro García Silva — 23240007
 * Cristobal Guerrero Fernandez — 23240014
 * OBJETIVO: Implementar local evidence en el backend Firebase Functions.
 */
import { access, open, realpath, stat } from 'node:fs/promises'
import { constants } from 'node:fs'
import { resolve, sep } from 'node:path'
import { ServiceError, type StoragePort } from './ports.js'

/** An authorized event maps to one JPEG in a private server directory. No uploads or directory listing. */
export function localEvidenceStorage(directory: string): StoragePort {
  const root = resolve(directory)
  return {
    kind: 'local',
    async available() {
      try {
        await access(root, constants.R_OK)
        return (await stat(root)).isDirectory()
      } catch {
        return false
      }
    },
    async download(path, maxBytes) {
      const match = /^moto_sos\/evidencias\/([\w-]{1,128})\.jpg$/.exec(path)
      if (!match)
        throw new ServiceError('invalid-argument', 'Ruta de evidencia local no permitida.')
      if (!Number.isInteger(maxBytes) || maxBytes < 4 || maxBytes > 12 * 1024 * 1024)
        throw new ServiceError('invalid-argument', 'Límite de evidencia no válido.')
      let actualRoot: string, actual: string
      try {
        actualRoot = await realpath(root)
        actual = await realpath(resolve(actualRoot, `${match[1]}.jpg`))
      } catch {
        throw new ServiceError(
          'not-found',
          'La fotografía no está disponible en el servidor local.',
        )
      }
      if (!actual.startsWith(actualRoot + sep))
        throw new ServiceError(
          'permission-denied',
          'La evidencia no pertenece a la carpeta privada.',
        )
      const file = await open(actual, 'r')
      try {
        const info = await file.stat()
        if (!info.isFile() || info.size < 4 || info.size > maxBytes)
          throw new ServiceError(
            'failed-precondition',
            'La fotografía no cumple el límite permitido.',
          )
        const buffer = Buffer.alloc(maxBytes + 1)
        let count = 0
        while (count < buffer.length) {
          const { bytesRead } = await file.read(buffer, count, buffer.length - count, null)
          if (bytesRead === 0) break
          count += bytesRead
        }
        if (
          count > maxBytes ||
          buffer[0] !== 255 ||
          buffer[1] !== 216 ||
          buffer[count - 2] !== 255 ||
          buffer[count - 1] !== 217
        )
          throw new ServiceError(
            'failed-precondition',
            'La evidencia local debe ser un JPEG válido dentro del tamaño permitido.',
          )
        return buffer.subarray(0, count)
      } finally {
        await file.close()
      }
    },
  }
}
