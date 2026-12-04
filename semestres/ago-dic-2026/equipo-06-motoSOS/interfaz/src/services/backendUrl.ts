/*
 * PROYECTO: MotoSOS
 * MATERIA: Sistemas Programables
 * INTEGRANTES:
 * Alan Mauricio Martínez Coronado — 23240005
 * Emmanuel Alejandro García Silva — 23240007
 * Cristobal Guerrero Fernandez — 23240014
 * OBJETIVO: Implementar la integración de datos backend Url de la interfaz.
 */
/** Keep tokens on HTTPS. Plain HTTP is limited to an explicit development loopback. */
export function resolveBackendUrl(
  configured: string | undefined,
  pageOrigin: string,
  allowLoopbackHttp: boolean,
): string | null {
  if (!configured) return null
  const url = new URL(configured === 'same-origin' ? pageOrigin : configured)
  const loopback = ['127.0.0.1', 'localhost', '[::1]'].includes(url.hostname)
  if (
    url.username ||
    url.password ||
    url.search ||
    url.hash ||
    (url.protocol !== 'https:' && !(url.protocol === 'http:' && loopback && allowLoopbackHttp))
  )
    throw new Error(
      'El servidor administrativo requiere HTTPS. En WiFi local también debes usar una conexión segura.',
    )
  return url.toString().replace(/\/$/, '')
}
