/*
 * PROYECTO: MotoSOS
 * MATERIA: Sistemas Programables
 * INTEGRANTES:
 * Alan Mauricio Martínez Coronado — 23240005
 * Emmanuel Alejandro García Silva — 23240007
 * Cristobal Guerrero Fernandez — 23240014
 * OBJETIVO: Verificar core mediante pruebas automatizadas.
 */
// @vitest-environment node
import { randomUUID } from 'node:crypto'
import { beforeEach, describe, expect, it } from 'vitest'
import { MotoSOSService, permissionSchema } from '../../functions/src/core/service'
import { currentAccess } from '../../functions/src/core/access'
import { eventProjections, telemetryProjection } from '../../functions/src/core/projections'
import { MemoryAuth, MemoryStore } from './memory'

let store: MemoryStore, auth: MemoryAuth, service: MotoSOSService, now: number
const admin = { uid: 'admin', motosos_active: true, motosos_admin: true }
const reader = { uid: 'reader', motosos_active: true, motosos_reader: true }
const permissions = { ...permissionSchema.parse({}), enviar_comandos: true }
beforeEach(async () => {
  now = Date.now()
  store = new MemoryStore()
  auth = new MemoryAuth()
  service = new MotoSOSService(
    store,
    auth,
    { available: async () => true, download: async () => new Uint8Array([1, 2, 3]) },
    () => now,
  )
  auth.users.set('admin', {
    uid: 'admin',
    disabled: false,
    customClaims: { motosos_active: true, motosos_admin: true },
  })
  auth.users.set('reader', {
    uid: 'reader',
    disabled: false,
    customClaims: { motosos_active: true, motosos_reader: true },
  })
  await store.set('moto_sos/usuarios/admin', { activo: true, rol: 'admin', permisos: {} })
  await store.set('moto_sos/usuarios/reader', {
    activo: true,
    rol: 'usuario',
    permisos: permissions,
  })
})
describe('frontera de confianza', () => {
  it.each(['SIMULACRO', 'CAPTURA_MANUAL', 'EMERGENCIA_CONFIRMADA'])(
    'conserva el origen %s en la vista de IA',
    (tipo) => {
      const views = eventProjections('origin', {
        timestamp: now,
        tipo,
        analisis_ia: { estado: 'OK' },
      })
      expect(views.analysis).toMatchObject({ timestamp: now, tipo })
      expect(views.base).toHaveProperty('tipo', tipo)
    },
  )
  it('la comprobación de servicios no escribe y distingue las capacidades de un lector', async () => {
    const before = structuredClone(store.data)
    const status = await service.getServiceStatus(reader)
    expect(status.administration).toBe(false)
    expect(store.data).toEqual(before)
  })
  it('resolver un incidente conserva la evidencia original y no genera órdenes físicas', async () => {
    const event = { tipo: 'EMERGENCIA_CONFIRMADA', timestamp: now }
    await store.set('moto_sos/historico_accidentes/incident', event)
    await service.resolveEmergency(admin, { eventId: 'incident', operationId: randomUUID() })
    expect(await store.get('moto_sos/historico_accidentes/incident')).toEqual(event)
    expect(await store.get('moto_sos/vistas/incidentes_activos/incident')).toBeNull()
    expect(await store.get('moto_sos/vistas/emergencias/incident/resolucion/estado')).toBe(
      'RESUELTA',
    )
    expect(await store.get('moto_sos/solicitudes_comando')).toBeNull()
  })
  it('retira privilegios de un token administrativo antiguo al degradar el perfil', async () => {
    await store.set('moto_sos/usuarios/admin/rol', 'usuario')
    await expect(service.listUsers(admin, {})).rejects.toMatchObject({ code: 'permission-denied' })
    await store.set('moto_sos/usuarios/admin/activo', false)
    await expect(service.getServiceStatus(admin)).rejects.toMatchObject({
      code: 'permission-denied',
    })
  })
  it('rechaza versiones de sesión antiguas y claims activos ausentes', async () => {
    await store.set('moto_sos/usuarios/reader/version_sesion', 1)
    await expect(currentAccess(auth, store, reader)).rejects.toMatchObject({
      code: 'permission-denied',
    })
    await expect(
      currentAccess(auth, store, { uid: 'admin', motosos_admin: true }),
    ).rejects.toMatchObject({ code: 'permission-denied' })
  })
  it('no admite más de 30 solicitudes simultáneas por usuario y dispositivo', async () => {
    const results = await Promise.allSettled(
      Array.from({ length: 35 }, () =>
        service.sendDeviceCommand(reader, {
          command: 'buzzer',
          value: 'ON',
          idempotencyKey: randomUUID(),
        }),
      ),
    )
    expect(results.filter((r) => r.status === 'fulfilled')).toHaveLength(30)
    expect(results.filter((r) => r.status === 'rejected')).toHaveLength(5)
    const queue = (await store.get('moto_sos/solicitudes_comando/reader')) as object
    expect(Object.keys(queue)).toHaveLength(30)
  })
  it('no duplica, no cambia el payload de un UUID y no extiende su caducidad', async () => {
    const input = { command: 'vibrador', value: 'OFF', idempotencyKey: randomUUID() }
    const first = await service.sendDeviceCommand(reader, input)
    expect(await service.sendDeviceCommand(reader, input)).toEqual(first)
    await expect(
      service.sendDeviceCommand(reader, { ...input, value: 'ON' }),
    ).rejects.toMatchObject({ code: 'already-exists' })
    now += 20000
    await expect(service.sendDeviceCommand(reader, input)).rejects.toMatchObject({
      code: 'deadline-exceeded',
    })
    expect(
      Object.keys((await store.get('moto_sos/solicitudes_comando/reader')) as object),
    ).toHaveLength(1)
  })
  it('deriva el rate limit del resultado confirmado de la transacción', async () => {
    store.transaction = async (_path, change) => {
      change({ windowStart: now, count: 29 } as never)
      change({ windowStart: now, count: 30 } as never)
      return { committed: false, value: null }
    }
    await expect(service.rateLimit('reader', 'test', 30, 60000)).rejects.toMatchObject({
      code: 'resource-exhausted',
    })
  })
  it('reconcilia una actualización parcial sin reabrir el perfil y sin incrementar dos veces la versión', async () => {
    const input = {
      operationId: randomUUID(),
      uid: 'reader',
      role: 'usuario',
      active: true,
      permissions: { ...permissions, enviar_comandos: false },
    }
    auth.failClaimsOnce = true
    await expect(service.updateUserAccess(admin, input)).rejects.toMatchObject({ code: 'internal' })
    expect(await store.get('moto_sos/usuarios/reader/acceso_bloqueado')).toBe(true)
    await expect(currentAccess(auth, store, reader)).rejects.toMatchObject({
      code: 'permission-denied',
    })
    await service.resumeAdminOperation(admin, { operationId: input.operationId })
    expect(await store.get('moto_sos/usuarios/reader/version_sesion')).toBe(1)
    expect(await store.get('moto_sos/usuarios/reader/acceso_bloqueado')).toBe(false)
    expect(
      await store.get(`moto_sos/operaciones_administrativas/${input.operationId}/estado`),
    ).toBe('OK')
    await expect(currentAccess(auth, store, reader)).rejects.toMatchObject({
      code: 'permission-denied',
    })
  })
  it('crea una cuenta una sola vez al reintentar y no persiste enlaces de activación', async () => {
    const input = {
      operationId: randomUUID(),
      name: 'Cuenta de prueba',
      email: 'test@example.invalid',
      role: 'usuario',
      active: true,
      permissions,
    }
    auth.failClaimsOnce = true
    await expect(service.createUser(admin, input)).rejects.toMatchObject({ code: 'internal' })
    await service.createUser(admin, input)
    expect(auth.creations).toBe(1)
    expect(JSON.stringify(store.data)).not.toContain('local-only-reset')
  })
  it('autoriza cada evidencia con el permiso y perfil vigente, y limita la ruta al evento', async () => {
    await store.set('moto_sos/historico_accidentes/event', {
      foto_storage: { estado: 'GUARDADO', ruta: 'moto_sos/evidencias/event.jpg' },
    })
    await expect(service.evidence(reader, 'event')).rejects.toMatchObject({
      code: 'permission-denied',
    })
    await store.set('moto_sos/usuarios/reader/permisos/ver_camara', true)
    expect(await service.evidence(reader, 'event')).toEqual(new Uint8Array([1, 2, 3]))
    await store.set('moto_sos/usuarios/reader/activo', false)
    await expect(service.evidence(reader, 'event')).rejects.toMatchObject({
      code: 'permission-denied',
    })
  })
  it('separa coordenadas, análisis y fotos de las proyecciones comunes', () => {
    const source = {
      bpm: 80,
      estado_emergencia: 'PREALERTA',
      tiempo_restante_ms: 4200,
      latitud: 21,
      longitud: -101,
      ubicacion: '21,-101',
      tipo: 'EMERGENCIA_CONFIRMADA',
      timestamp: now,
      analisis_ia: { estado: 'OK', placas_candidatas: [{ texto: 'LOCAL' }] },
      foto_local: 'event.jpg',
      foto_anotada_local: 'event_analizada.jpg',
      foto_storage: {
        estado: 'GUARDADO',
        origen: 'LOCAL_PRIVADO',
        ruta: 'moto_sos/evidencias/event.jpg',
      },
      mensaje_telegram: 'texto con coordenadas',
    }
    expect(telemetryProjection(source)).toEqual({
      bpm: 80,
      estado_emergencia: 'PREALERTA',
      tiempo_restante_ms: 4200,
    })
    const views = eventProjections('event', source)
    expect(JSON.stringify(views.base)).not.toMatch(/latitud|placas|foto|coordenadas/)
    expect(views.location).toHaveProperty('latitud', 21)
    expect(views.analysis).toHaveProperty('analisis_ia')
    expect(views.photo).toHaveProperty('foto_storage')
    expect(views.photo).toHaveProperty('foto_local', 'event.jpg')
    expect(views.photo).toHaveProperty('foto_anotada_local', 'event_analizada.jpg')
  })
})
