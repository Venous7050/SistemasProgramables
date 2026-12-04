/*
 * PROYECTO: MotoSOS
 * MATERIA: Sistemas Programables
 * INTEGRANTES:
 * Alan Mauricio Martínez Coronado — 23240005
 * Emmanuel Alejandro García Silva — 23240007
 * Cristobal Guerrero Fernandez — 23240014
 * OBJETIVO: Verificar database rules mediante pruebas automatizadas.
 */
// @vitest-environment node
import { readFileSync } from 'node:fs'
import {
  initializeTestEnvironment,
  assertFails,
  assertSucceeds,
  type RulesTestEnvironment,
} from '@firebase/rules-unit-testing'
import { get, set, ref, query, orderByChild, limitToLast, serverTimestamp } from 'firebase/database'
import { afterAll, beforeAll, describe, expect, it } from 'vitest'
const claims = { motosos_active: true, motosos_reader: true }
describe.skipIf(!process.env.FIREBASE_DATABASE_EMULATOR_HOST)(
  'autorización independiente y revocación RTDB',
  () => {
    let environment: RulesTestEnvironment
    beforeAll(async () => {
      environment = await initializeTestEnvironment({
        projectId: 'demo-motosos-rules',
        database: {
          host: process.env.FIREBASE_DATABASE_EMULATOR_HOST?.split(':')[0] || '127.0.0.1',
          port: Number(process.env.FIREBASE_DATABASE_EMULATOR_HOST?.split(':')[1] || 19000),
          rules: readFileSync('database.rules.json', 'utf8'),
        },
      })
      await environment.withSecurityRulesDisabled((context) =>
        set(ref(context.database(), 'moto_sos'), {
          usuarios: {
            admin: { activo: true, rol: 'admin', permisos: {} },
            oldadmin: { activo: false, rol: 'admin', permisos: {} },
            demoted: { activo: true, rol: 'usuario', permisos: {} },
            versioned: {
              activo: true,
              rol: 'usuario',
              version_sesion: 1,
              permisos: { ver_telemetria: true },
            },
            inactive: { activo: false, rol: 'usuario', permisos: { ver_telemetria: true } },
            reader: { activo: true, rol: 'usuario', permisos: { ver_telemetria: true } },
            gps: { activo: true, rol: 'usuario', permisos: { ver_ubicacion: true } },
            ai: { activo: true, rol: 'usuario', permisos: { ver_ia: true } },
            camera: { activo: true, rol: 'usuario', permisos: { ver_camara: true } },
            emergencies: { activo: true, rol: 'usuario', permisos: { ver_emergencias: true } },
            operator: { activo: true, rol: 'usuario', permisos: { enviar_comandos: true } },
            combined: {
              activo: true,
              rol: 'usuario',
              permisos: {
                ver_telemetria: true,
                ver_ubicacion: true,
                ver_emergencias: true,
                ver_ia: true,
                ver_camara: true,
              },
            },
          },
          telemetria_actual: { bpm: 80, latitud: 21, longitud: -101 },
          historico_accidentes: {
            event: {
              timestamp: 1,
              latitud: 21,
              analisis_ia: { estado: 'OK' },
              foto_storage: { ruta: 'private' },
            },
          },
          auditoria: { entry: { timestamp: 1, accion: 'TEST' } },
          vistas: {
            meta: { completa: true },
            telemetria: { bpm: 80 },
            gps: { latitud: 21, longitud: -101 },
            ultima_ubicacion: { latitud: 21, longitud: -101, timestamp: 1 },
            emergencias: { event: { timestamp: 1, tipo: 'EMERGENCIA_CONFIRMADA' } },
            analisis: { event: { timestamp: 1, tipo: 'SIMULACRO', analisis_ia: { estado: 'OK' } } },
            fotografias: { event: { timestamp: 1, foto_storage: { ruta: 'private' } } },
          },
        }),
      )
    })
    afterAll(async () => environment?.cleanup())
    const db = (uid: string, extra = {}) =>
      environment.authenticatedContext(uid, { ...claims, ...extra }).database()
    const read = (uid: string, path: string, extra = {}) => get(ref(db(uid, extra), path))
    it('permite telemetría sin revelar ubicación, análisis ni fotos', async () => {
      const result = await assertSucceeds(read('reader', 'moto_sos/vistas/telemetria'))
      expect(result.val()).toEqual({ bpm: 80 })
      for (const path of [
        'telemetria_actual',
        'historico_accidentes/event',
        'vistas/gps',
        'vistas/analisis/event',
        'vistas/fotografias/event',
      ])
        await assertFails(read('reader', 'moto_sos/' + path))
    })
    it.each([
      ['gps', 'gps', 'analisis/event'],
      ['ai', 'analisis/event', 'gps'],
      ['camera', 'fotografias/event', 'analisis/event'],
      ['emergencies', 'emergencias/event', 'fotografias/event'],
    ])('permiso %s independiente', async (uid, allowed, denied) => {
      await assertSucceeds(read(uid, 'moto_sos/vistas/' + allowed))
      await assertFails(read(uid, 'moto_sos/vistas/' + denied))
      await assertFails(read(uid, 'moto_sos/historico_accidentes/event'))
    })
    it('combina permisos sin dar acceso al objeto legado completo', async () => {
      for (const path of [
        'telemetria',
        'gps',
        'emergencias/event',
        'analisis/event',
        'fotografias/event',
      ])
        await assertSucceeds(read('combined', 'moto_sos/vistas/' + path))
      await assertFails(read('combined', 'moto_sos/historico_accidentes/event'))
    })
    it('un lector de IA distingue el simulacro sin acceder al historial completo', async () => {
      const result = await assertSucceeds(read('ai', 'moto_sos/vistas/analisis/event'))
      expect(result.child('tipo').val()).toBe('SIMULACRO')
      await assertFails(read('ai', 'moto_sos/historico_accidentes/event'))
      await assertFails(read('ai', 'moto_sos/vistas/emergencias/event'))
    })
    it('deniega anónimos, cuentas inactivas y versiones revocadas', async () => {
      await assertFails(
        get(ref(environment.unauthenticatedContext().database(), 'moto_sos/vistas/telemetria')),
      )
      await assertFails(read('inactive', 'moto_sos/vistas/telemetria'))
      await assertFails(read('versioned', 'moto_sos/vistas/telemetria'))
      await assertSucceeds(
        read('versioned', 'moto_sos/vistas/telemetria', { motosos_session_version: 1 }),
      )
    })
    it('un token administrativo antiguo no ignora actividad ni rol vigentes', async () => {
      for (const uid of ['oldadmin', 'demoted'])
        for (const path of ['telemetria_actual', 'auditoria/entry', 'usuarios'])
          await assertFails(read(uid, 'moto_sos/' + path, { motosos_admin: true }))
      await assertSucceeds(read('admin', 'moto_sos/telemetria_actual', { motosos_admin: true }))
    })
    it('admite solo la creación RTDB propia, vigente e inmutable', async () => {
      const id = '00000000-0000-4000-8000-000000000000'
      const request = {
        timestamp: serverTimestamp(),
        expira_en: Date.now() + 15_000,
        comando: 'buzzer',
        valor: 'ON',
        estado: 'PENDIENTE',
      }
      const target = ref(db('operator'), `moto_sos/solicitudes_comando/operator/${id}`)
      await assertSucceeds(set(target, request))
      await assertFails(set(target, request))
      await assertFails(set(ref(db('operator'), 'moto_sos/comandos/buzzer'), 'ON'))
      await assertFails(
        set(ref(db('operator'), `moto_sos/solicitudes_comando/operator/${id}/estado`), 'EJECUTADO'),
      )
      await assertFails(
        set(
          ref(
            db('operator'),
            'moto_sos/solicitudes_comando/otro/10000000-0000-4000-8000-000000000000',
          ),
          request,
        ),
      )
    })
    it('exige consultas acotadas en colecciones y protege roles', async () => {
      await assertFails(read('admin', 'moto_sos/historico_accidentes', { motosos_admin: true }))
      await assertSucceeds(
        get(
          query(
            ref(db('admin', { motosos_admin: true }), 'moto_sos/historico_accidentes'),
            orderByChild('timestamp'),
            limitToLast(25),
          ),
        ),
      )
      await assertFails(set(ref(db('reader'), 'moto_sos/usuarios/reader/rol'), 'admin'))
    })
    it('rechaza TTL vencido, comandos desconocidos, campos extra y cancelación sin prealerta', async () => {
      const valid = {
        timestamp: serverTimestamp(),
        expira_en: Date.now() + 15000,
        comando: 'buzzer',
        valor: 'ON',
        estado: 'PENDIENTE',
      }
      const invalids = [
        { expira_en: Date.now() - 1000 },
        { expira_en: Date.now() + 60000 },
        { comando: 'otro' },
        { valor: 'AUTO' },
        { estado: 'EJECUTADO' },
        { salida_gpio: true },
        { comando: 'cancelar' },
      ]
      for (const [index, invalid] of invalids.entries()) {
        const id = `00000000-0000-4000-8000-${String(index + 1).padStart(12, '0')}`
        await assertFails(
          set(ref(db('operator'), `moto_sos/solicitudes_comando/operator/${id}`), {
            ...valid,
            ...invalid,
          }),
        )
      }
    })
  },
)
