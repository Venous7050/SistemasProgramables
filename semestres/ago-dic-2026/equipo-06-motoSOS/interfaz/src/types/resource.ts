/*
 * PROYECTO: MotoSOS
 * MATERIA: Sistemas Programables
 * INTEGRANTES:
 * Alan Mauricio Martínez Coronado — 23240005
 * Emmanuel Alejandro García Silva — 23240007
 * Cristobal Guerrero Fernandez — 23240014
 * OBJETIVO: Implementar resource en Interfaz\src\types.
 */
export type ResourceStatus =
  'loading' | 'ready' | 'empty' | 'stale' | 'error' | 'forbidden' | 'offline'
export function resourceError(error: unknown): { status: 'error' | 'forbidden'; message: string } {
  const code = error && typeof error === 'object' && 'code' in error ? String(error.code) : ''
  if (/permission.denied|unauthenticated|forbidden/i.test(code))
    return {
      status: 'forbidden',
      message: 'Tu sesión no tiene permiso vigente para consultar este recurso.',
    }
  return {
    status: 'error',
    message: 'No se pudo sincronizar este recurso. Revisa la conexión y vuelve a intentarlo.',
  }
}
