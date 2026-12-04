/*
 * PROYECTO: MotoSOS
 * MATERIA: Sistemas Programables
 * INTEGRANTES:
 * Alan Mauricio Martínez Coronado — 23240005
 * Emmanuel Alejandro García Silva — 23240007
 * Cristobal Guerrero Fernandez — 23240014
 * OBJETIVO: Implementar el servicio local start demo del gateway web.
 */
import { emulatorEnvironment } from '../scripts/demo-environment.mjs'
Object.assign(process.env, emulatorEnvironment)
await import('./admin-server.mjs')
