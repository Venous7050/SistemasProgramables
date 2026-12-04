/*
 * PROYECTO: MotoSOS
 * MATERIA: Sistemas Programables
 * INTEGRANTES:
 * Alan Mauricio Martínez Coronado — 23240005
 * Emmanuel Alejandro García Silva — 23240007
 * Cristobal Guerrero Fernandez — 23240014
 * OBJETIVO: Implementar el servicio local runtime config d del gateway web.
 */
export const webRoot: string
export const bridgeRoot: string
export const envFile: string
export function runtimeConfig(): { gatewayPort: number; webPort: number; gatewayOrigin: string; webOrigin: string }
