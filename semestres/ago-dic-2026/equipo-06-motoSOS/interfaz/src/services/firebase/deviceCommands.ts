/*
 * PROYECTO: MotoSOS
 * MATERIA: Sistemas Programables
 * INTEGRANTES:
 * Alan Mauricio Martínez Coronado — 23240005
 * Emmanuel Alejandro García Silva — 23240007
 * Cristobal Guerrero Fernandez — 23240014
 * OBJETIVO: Implementar la integración de datos device Commands de la interfaz.
 */
import { onValue, ref, serverTimestamp, set, type DataSnapshot } from 'firebase/database'
import { getFirebaseServices } from './config'
import type { CommandName, CommandValue } from '@/types/domain'
export type CommandRequest = {
  timestamp: number
  expira_en: number
  comando: CommandName
  valor: CommandValue
  estado: 'PENDIENTE' | 'PROCESANDO' | 'PUBLICADO_MQTT' | 'ERROR' | 'RECHAZADO' | 'EXPIRADO'
  codigo?: string
  mensaje?: string
  topico?: string
  recibido?: number
  finalizado?: number
}
async function createRequest(command: CommandName, value: CommandValue) {
  const { auth, database } = getFirebaseServices()
  const user = auth.currentUser
  if (!user) throw new Error('Debes iniciar sesión para enviar comandos.')
  const requestId = crypto.randomUUID()
  const localExpiresAt = Date.now() + 15_000
  // .info es estado local del SDK. get() intenta consultar esa ruta al servidor
  // y RTDB responde "Invalid token in path" antes de crear la solicitud.
  const offsetSnapshot = await new Promise<DataSnapshot>((resolve, reject) => {
    onValue(ref(database, '.info/serverTimeOffset'), resolve, reject, { onlyOnce: true })
  })
  const offset = Number(offsetSnapshot.val())
  const expiresAt = localExpiresAt + (Number.isFinite(offset) ? offset : 0)
  const path = `moto_sos/solicitudes_comando/${user.uid}/${requestId}`
  if (Date.now() >= localExpiresAt) throw new Error('La solicitud venció antes de registrarse.')
  await set(ref(database, path), {
    timestamp: serverTimestamp(),
    expira_en: expiresAt,
    comando: command,
    valor: value,
    estado: 'PENDIENTE',
  })
  return { requestId, path, expiresAt: localExpiresAt }
}
export async function submitDeviceCommand(command: CommandName, value: CommandValue) {
  let timer: ReturnType<typeof setTimeout> | undefined
  try {
    return await Promise.race([
      createRequest(command, value),
      new Promise<never>((_, reject) => {
        timer = setTimeout(
          () =>
            reject(
              new Error(
                'No llegó confirmación de RTDB a tiempo. El envío puede ser indeterminado; la solicitud conserva su vencimiento original.',
              ),
            ),
          15_000,
        )
      }),
    ])
  } finally {
    clearTimeout(timer)
  }
}
export function commandErrorMessage(error: unknown) {
  const code = error && typeof error === 'object' && 'code' in error ? String(error.code) : ''
  if (/permission.denied|unauthenticated/i.test(code))
    return 'Permiso denegado o sesión revocada. Revisa el acceso y la vigencia de la prealerta.'
  if (/resource.exhausted/i.test(code))
    return 'Se alcanzó el límite de solicitudes. Espera antes de volver a solicitar una acción.'
  if (/unavailable|network|disconnected|internal/i.test(code))
    return 'Realtime Database no está disponible. La orden no se pudo registrar.'
  return error instanceof Error ? error.message : 'No se pudo admitir la solicitud.'
}
