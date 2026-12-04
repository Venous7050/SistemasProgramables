/*
 * PROYECTO: MotoSOS
 * MATERIA: Sistemas Programables
 * INTEGRANTES:
 * Alan Mauricio Martínez Coronado — 23240005
 * Emmanuel Alejandro García Silva — 23240007
 * Cristobal Guerrero Fernandez — 23240014
 * OBJETIVO: Implementar contracts d en Interfaz\shared.
 */
export type Permission =
  | 'ver_telemetria'
  | 'ver_ubicacion'
  | 'ver_emergencias'
  | 'ver_camara'
  | 'ver_ia'
  | 'enviar_comandos'
export type Permissions = Record<Permission, boolean>
export type Role = 'admin' | 'usuario'
export type Command = 'buzzer' | 'vibrador' | 'ventilador' | 'cancelar'
export type CommandValue = 'ON' | 'OFF'
export interface AdminUser {
  uid: string
  email: string
  displayName: string
  disabled: boolean
  role: Role
  active: boolean
  blocked?: boolean
  pendingOperationId?: string
  permissions: Permissions
  creationTime?: string
  lastSignInTime?: string
}
export interface UserInput {
  name: string
  email: string
  role: Role
  active: boolean
  permissions: Permissions
  operationId: string
}
export interface AccessInput {
  uid: string
  role: Role
  active: boolean
  permissions: Permissions
  operationId: string
}
export interface UserPage {
  users: AdminUser[]
  nextPageToken?: string
}
export type CapabilityState =
  | 'unconfigured'
  | 'configured'
  | 'reachable'
  | 'authenticated'
  | 'working'
  | 'unavailable'
  | 'forbidden'
export interface BackendStatus {
  checkedAt: number
  authenticated: boolean
  administration: boolean
  commandAdmission: boolean
  projections: boolean
  storage: { state: CapabilityState; detail: string }
  camera: { state: CapabilityState; detail: string; streaming: boolean }
}
