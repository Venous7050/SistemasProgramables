/*
 * PROYECTO: MotoSOS
 * MATERIA: Sistemas Programables
 * INTEGRANTES:
 * Alan Mauricio Martínez Coronado — 23240005
 * Emmanuel Alejandro García Silva — 23240007
 * Cristobal Guerrero Fernandez — 23240014
 * OBJETIVO: Verificar command transport mediante pruebas automatizadas.
 */
// @vitest-environment node
import { readFileSync } from 'node:fs'
import { initializeTestEnvironment, type RulesTestEnvironment } from '@firebase/rules-unit-testing'
import { get, ref, set, type Database } from 'firebase/database'
import { afterAll, beforeAll, describe, expect, it, vi } from 'vitest'
import { submitDeviceCommand } from '@/services/firebase/deviceCommands'

const { state } = vi.hoisted(() => ({
  state: {
    services: null as { database: Database; auth: { currentUser: { uid: string } } } | null,
  },
}))
vi.mock('@/services/firebase/config', () => ({ getFirebaseServices: () => state.services }))

describe.skipIf(!process.env.FIREBASE_DATABASE_EMULATOR_HOST)(
  'transporte de comandos con SDK y RTDB reales aislados',
  () => {
    let environment: RulesTestEnvironment
    beforeAll(async () => {
      const [host, port] = process.env.FIREBASE_DATABASE_EMULATOR_HOST!.split(':')
      environment = await initializeTestEnvironment({
        projectId: 'demo-motosos-command-transport',
        database: { host, port: Number(port), rules: readFileSync('database.rules.json', 'utf8') },
      })
      await environment.withSecurityRulesDisabled((context) =>
        set(ref(context.database(), 'moto_sos/usuarios/operador'), {
          activo: true,
          rol: 'usuario',
          permisos: { enviar_comandos: true },
        }),
      )
      state.services = {
        database: environment
          .authenticatedContext('operador', {
            motosos_active: true,
            motosos_reader: true,
          })
          .database() as unknown as Database,
        auth: { currentUser: { uid: 'operador' } },
      }
    })
    afterAll(async () => {
      await environment?.cleanup()
      state.services = null
    })

    it('reproduce el error original al usar get en la ruta local .info', async () => {
      await expect(get(ref(state.services!.database, '.info/serverTimeOffset'))).rejects.toThrow(
        /Invalid token in path/i,
      )
    })

    it('registra OFF mediante el servicio real sin tocar MQTT ni datos productivos', async () => {
      const request = await submitDeviceCommand('buzzer', 'OFF')
      const stored = (await get(ref(state.services!.database, request.path))).val()
      expect(stored).toMatchObject({ comando: 'buzzer', valor: 'OFF', estado: 'PENDIENTE' })
      expect(stored.timestamp).toBeTypeOf('number')
      expect(stored.expira_en - stored.timestamp).toBeGreaterThan(0)
      expect(stored.expira_en - stored.timestamp).toBeLessThanOrEqual(20000)
    })
  },
)
