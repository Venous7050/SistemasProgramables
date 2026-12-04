/*
 * PROYECTO: MotoSOS
 * MATERIA: Sistemas Programables
 * INTEGRANTES:
 * Alan Mauricio Martínez Coronado — 23240005
 * Emmanuel Alejandro García Silva — 23240007
 * Cristobal Guerrero Fernandez — 23240014
 * OBJETIVO: Automatizar el procedimiento backfill demo del proyecto MotoSOS.
 */
import { emulatorEnvironment } from './demo-environment.mjs'
Object.assign(process.env, emulatorEnvironment)
await import('./backfill-views.mjs')
