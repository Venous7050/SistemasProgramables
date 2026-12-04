/*
 * PROYECTO: MotoSOS
 * MATERIA: Sistemas Programables
 * INTEGRANTES:
 * Alan Mauricio Martínez Coronado — 23240005
 * Emmanuel Alejandro García Silva — 23240007
 * Cristobal Guerrero Fernandez — 23240014
 * OBJETIVO: Implementar formatters en Interfaz\src\utils.
 */
export { errorMessage, formatDateTime, formatRelative, formatValue } from './format'

const labels: Record<string, string> = {
  NORMAL: 'En funcionamiento',
  DESCONECTADO: 'Desconectado',
  DESCONOCIDO: 'No disponible',
  ALERTA_PENDIENTE: 'Alerta pendiente',
  EMERGENCIA_CONFIRMADA: 'Impacto confirmado',
  EMERGENCIA_REAL: 'Alerta SOS confirmada',
  FALSA_ALARMA: 'Falsa alarma',
  SIMULACRO: 'Simulacro',
  CAPTURA_MANUAL: 'Captura manual',
  SIN_NMEA: 'Sin señal satelital',
  POSICION_ACTUAL: 'En tiempo real',
  ULTIMA_POSICION_CONOCIDA: 'Última posición conocida',
  POSICION_CADUCADA: 'Posición caducada',
  SIN_DATOS: 'Sin datos de posición',
  SIN_FIX: 'Buscando señal',
  BUSCANDO: 'Buscando señal',
  GPS_ACTUAL: 'En tiempo real',
  ULTIMA_CONOCIDA: 'Última ubicación',
  SIN_GPS: 'Sin ubicación',
  NO_DISPONIBLE: 'No disponible',
  DISPONIBLE: 'Disponible',
  VALIDO: 'Señal disponible',
  NOTIFICADO: 'Notificado',
  PROCESANDO: 'En proceso',
  PENDIENTE: 'Pendiente',
  SIN_FOTO: 'Sin fotografía',
  GUARDADO: 'Guardado',
  ENVIADO: 'Enviado',
  ENVIADA: 'Enviada',
  ERROR: 'Error',
  OK: 'Correcto',
  ACTIVO: 'Activo',
  INACTIVO: 'Inactivo',
  DESACTIVADO: 'Desactivado',
  LISTO: 'Listo',
  RECHAZADO: 'Rechazado',
  EXPIRADO: 'Vencido',
  PUBLICADO_MQTT: 'Solicitud transmitida',
  SOLICITAR_COMANDO: 'Comando remoto enviado',
  CREAR_USUARIO: 'Cuenta creada',
  ACTUALIZAR_USUARIO: 'Acceso actualizado',
  ACTUALIZAR_ACCESO: 'Permisos actualizados',
  ACTUALIZAR_PERFIL_PROPIO: 'Perfil actualizado',
  GENERAR_RESET_LINK: 'Enlace de acceso generado',
  RESTABLECER_ACCESO: 'Acceso restablecido',
  admin: 'Administrador',
  usuario: 'Usuario autorizado',
}

/** Presentation only: raw values are retained in queries, filters and commands. */
export function formatLabel(value?: string | null): string {
  if (!value?.trim()) return 'No disponible'
  if (labels[value]) return labels[value]
  if (
    /^[A-ZÁÉÍÓÚÑ][A-ZÁÉÍÓÚÑ ]+$/.test(value) &&
    !['BPM', 'GPS', 'OCR', 'MQTT', 'ON', 'OFF', 'IA'].includes(value)
  )
    return value.toLowerCase().replace(/^./, (letter) => letter.toUpperCase())
  return value.replace(
    /\b[A-Z][A-Z0-9]*(?:_[A-Z0-9]+)+\b/g,
    (token) =>
      labels[token] ??
      token
        .toLowerCase()
        .replaceAll('_', ' ')
        .replace(/^./, (letter) => letter.toUpperCase()),
  )
}

export function formatGps(value?: string | null, available = false) {
  return value ? formatLabel(value) : available ? 'Señal disponible' : 'Sin señal satelital'
}

export function isEmptyMetric(value: string) {
  return /^(sin lectura|sin señal satelital|no disponibles?|sin fecha|sin posición|desconocido)$/i.test(
    value.trim(),
  )
}

export function splitMetricValue(value: string) {
  const match = value.match(/^(-?[\d.,]+)\s+(BPM|°C|G|min|s)$/)
  return match ? { number: match[1], unit: match[2] } : null
}

export function friendlyError(message: string, context: 'accounts' | 'general' = 'general') {
  if (
    /internal|\[\d+\]|functions\/|firebase|permission_denied|network|failed to fetch/i.test(message)
  ) {
    return context === 'accounts'
      ? 'No se pudo sincronizar con el servidor de cuentas.'
      : 'No se pudo sincronizar la información. Revisa tu conexión e inténtalo de nuevo.'
  }
  return message.replace(/\b[A-Z][A-Z0-9]*(?:_[A-Z0-9]+)+\b/g, (token) => formatLabel(token))
}

export function formatCommandTarget(details?: Record<string, unknown>) {
  const name = details?.command ?? details?.comando
  const value = details?.value ?? details?.valor
  const names: Record<string, string> = {
    buzzer: 'Buzzer',
    vibrador: 'Vibrador',
    ventilador: 'Ventilador',
    cancelar: 'Cancelar prealerta',
  }
  return typeof name === 'string'
    ? `${names[name] ?? formatLabel(name)}${typeof value === 'string' ? `: ${value}` : ''}`
    : null
}
