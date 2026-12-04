/*
 * PROYECTO: MotoSOS
 * MATERIA: Sistemas Programables
 * INTEGRANTES:
 * Alan Mauricio Martínez Coronado — 23240005
 * Emmanuel Alejandro García Silva — 23240007
 * Cristobal Guerrero Fernandez — 23240014
 * OBJETIVO: Implementar format en Interfaz\src\utils.
 */
import { friendlyError } from './formatters'

export function formatDateTime(value?: number | string | null): string {
  if (value === null || value === undefined || value === '') return 'No disponible'
  const date = typeof value === 'number' ? new Date(value) : new Date(value)
  if (Number.isNaN(date.getTime())) return 'No disponible'
  return new Intl.DateTimeFormat('es-MX', {
    dateStyle: 'medium',
    timeStyle: 'medium',
    timeZone: 'America/Mexico_City',
  }).format(date)
}

export function formatRelative(value?: number | null): string {
  if (!value) return 'Sin fecha válida'
  const seconds = Math.max(0, Math.round((Date.now() - value) / 1000))
  if (seconds < 60) return `hace ${seconds} s`
  if (seconds < 3600) return `hace ${Math.floor(seconds / 60)} min`
  if (seconds < 86400) return `hace ${Math.floor(seconds / 3600)} h`
  return `hace ${Math.floor(seconds / 86400)} días`
}

export function formatValue(value: number | null | undefined, unit = '', digits = 0): string {
  if (value === null || value === undefined || !Number.isFinite(value)) return 'Sin lectura'
  return `${value.toFixed(digits)}${unit ? ` ${unit}` : ''}`
}

export function safeHttpsUrl(value: unknown): string | null {
  if (typeof value !== 'string') return null
  try {
    const url = new URL(value)
    return url.protocol === 'https:' ? url.toString() : null
  } catch {
    return null
  }
}

export function errorMessage(error: unknown): string {
  const code =
    typeof error === 'object' && error && 'code' in error
      ? String((error as { code: unknown }).code)
      : ''
  const messages: Record<string, string> = {
    'auth/invalid-credential': 'Correo o contraseña incorrectos.',
    'auth/invalid-email': 'El correo no tiene un formato válido.',
    'auth/too-many-requests': 'Demasiados intentos. Espera un momento antes de continuar.',
    'auth/user-disabled': 'La cuenta está deshabilitada. Contacta al administrador.',
    'auth/network-request-failed': 'No fue posible contactar a Firebase. Revisa tu conexión.',
    'functions/permission-denied': 'No tienes permiso para realizar esta acción.',
    'functions/failed-precondition': 'La operación no está disponible en el estado actual.',
    'functions/unavailable': 'El servicio administrativo no está disponible.',
    'functions/internal': 'No se pudo sincronizar con el servidor de cuentas.',
    'functions/not-found': 'El servicio de cuentas no está disponible en este momento.',
  }
  if (messages[code]) return messages[code]
  return error instanceof Error ? friendlyError(error.message) : 'Ocurrió un error inesperado.'
}
