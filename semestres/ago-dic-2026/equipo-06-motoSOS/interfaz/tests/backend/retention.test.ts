/*
 * PROYECTO: MotoSOS
 * MATERIA: Sistemas Programables
 * INTEGRANTES:
 * Alan Mauricio Martínez Coronado — 23240005
 * Emmanuel Alejandro García Silva — 23240007
 * Cristobal Guerrero Fernandez — 23240014
 * OBJETIVO: Verificar retention mediante pruebas automatizadas.
 */
// @vitest-environment node
import { expect, it } from 'vitest'
import { terminalCommandExpired } from '../../functions/src/core/retention'
it('retiene pendientes, recientes y registros malformados; solo propone terminales antiguos', () => {
  const now = Date.now(),
    old = {
      estado: 'PUBLICADO_MQTT',
      timestamp: now - 8 * 86400000,
      expira_en: now - 8 * 86400000 + 15000,
    }
  expect(terminalCommandExpired(old, now)).toBe(true)
  expect(terminalCommandExpired({ ...old, estado: 'PENDIENTE' }, now)).toBe(false)
  expect(terminalCommandExpired({ ...old, estado: 'PROCESANDO' }, now)).toBe(false)
  expect(terminalCommandExpired({ ...old, timestamp: now - 1000 }, now)).toBe(false)
  expect(terminalCommandExpired({ ...old, timestamp: NaN }, now)).toBe(false)
  expect(terminalCommandExpired({ ...old, expira_en: undefined }, now)).toBe(false)
})
