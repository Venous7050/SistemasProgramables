/*
 * PROYECTO: MotoSOS
 * MATERIA: Sistemas Programables
 * INTEGRANTES:
 * Alan Mauricio Martínez Coronado — 23240005
 * Emmanuel Alejandro García Silva — 23240007
 * Cristobal Guerrero Fernandez — 23240014
 * OBJETIVO: Implementar permissions en Interfaz\src\config.
 */
import type { Permission, Permissions } from '../../shared/contracts'

export const permissionLabels: Record<Permission, string> = {
  ver_telemetria: 'Telemetría',
  ver_ubicacion: 'Ubicación',
  ver_emergencias: 'Emergencias',
  ver_camara: 'Cámara',
  ver_ia: 'Inteligencia artificial',
  enviar_comandos: 'Enviar comandos',
}
export const deniedPermissions: Permissions = {
  ver_telemetria: false,
  ver_ubicacion: false,
  ver_emergencias: false,
  ver_camara: false,
  ver_ia: false,
  enviar_comandos: false,
}
export const defaultNewUserPermissions: Permissions = {
  ...deniedPermissions,
  ver_telemetria: true,
  ver_ubicacion: true,
  ver_emergencias: true,
}
