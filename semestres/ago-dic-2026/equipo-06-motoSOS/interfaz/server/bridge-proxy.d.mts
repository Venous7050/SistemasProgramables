/*
 * PROYECTO: MotoSOS
 * MATERIA: Sistemas Programables
 * INTEGRANTES:
 * Alan Mauricio Martínez Coronado — 23240005
 * Emmanuel Alejandro García Silva — 23240007
 * Cristobal Guerrero Fernandez — 23240014
 * OBJETIVO: Implementar el servicio local bridge proxy d del gateway web.
 */
import type { IncomingMessage, ServerResponse } from 'node:http'
export function createBridgeProxy(): (request: IncomingMessage, response: ServerResponse, next: (err?: unknown) => void) => void
