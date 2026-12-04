/*
 * PROYECTO: MotoSOS
 * MATERIA: Sistemas Programables
 * INTEGRANTES:
 * Alan Mauricio Martínez Coronado — 23240005
 * Emmanuel Alejandro García Silva — 23240007
 * Cristobal Guerrero Fernandez — 23240014
 * OBJETIVO: Implementar service en el backend Firebase Functions.
 */
import { createHash, randomUUID } from 'node:crypto'
import { z } from 'zod'
import type { BackendStatus, Permissions, Role } from '../../../shared/contracts.js'
import { requirePermission } from './access.js'
import { projectEvent } from './projections.js'
import {
  record,
  ServiceError,
  type ActorToken,
  type AuthPort,
  type Profile,
  type StoragePort,
  type StorePort,
} from './ports.js'

export const permissionSchema = z.object({
  ver_telemetria: z.boolean().default(false),
  ver_ubicacion: z.boolean().default(false),
  ver_emergencias: z.boolean().default(false),
  ver_camara: z.boolean().default(false),
  ver_ia: z.boolean().default(false),
  enviar_comandos: z.boolean().default(false),
})
const operationId = z.uuid()
const createSchema = z.object({
  operationId,
  name: z.string().trim().min(2).max(80),
  email: z.email().transform((v) => v.toLowerCase()),
  role: z.enum(['admin', 'usuario']),
  active: z.boolean(),
  permissions: permissionSchema,
})
const accessSchema = z.object({
  operationId,
  uid: z.string().min(1).max(128),
  role: z.enum(['admin', 'usuario']),
  active: z.boolean(),
  permissions: permissionSchema,
})
type Operation = {
  actor_uid: string
  action: string
  target_uid: string
  payload: Record<string, unknown>
  digest: string
  timestamp: number
  estado: string
  stage?: string
  version?: number
  lease_id?: string
  lease_until?: number
  error?: string
}
type Admission = {
  requests: Record<string, { uid: string; timestamp: number; expira_en: number; digest: string }>
}
const hash = (value: unknown) => createHash('sha256').update(JSON.stringify(value)).digest('hex')
function parse<T>(schema: z.ZodType<T>, value: unknown): T {
  const result = schema.safeParse(value)
  if (!result.success)
    throw new ServiceError('invalid-argument', 'Revisa los datos de la operación.')
  return result.data
}
const claims = (role: Role, active: boolean, version: number) => ({
  motosos_admin: role === 'admin',
  motosos_reader: active,
  motosos_active: active,
  motosos_session_version: version,
})

export class MotoSOSService {
  constructor(
    readonly store: StorePort,
    readonly auth: AuthPort,
    readonly storage: StoragePort,
    readonly now = () => Date.now(),
  ) {}

  async rateLimit(uid: string, action: string, limit: number, windowMs: number) {
    const now = this.now()
    const outcome = await this.store.transaction<{ windowStart: number; count: number }>(
      `moto_sos/limites_funciones/${uid}/${action}`,
      (current) => {
        if (!current || now - current.windowStart >= windowMs) return { windowStart: now, count: 1 }
        if (current.count >= limit) return undefined
        return { windowStart: current.windowStart, count: current.count + 1 }
      },
    )
    if (!outcome.committed)
      throw new ServiceError('resource-exhausted', 'Demasiadas operaciones. Intenta más tarde.')
  }

  private async operation(
    token: ActorToken,
    action: string,
    target: string,
    payload: Record<string, unknown>,
    work: (
      op: Operation,
      save: (stage: string, extra?: Partial<Operation>) => Promise<void>,
    ) => Promise<void>,
    administrator = true,
  ) {
    const access = await requirePermission(
      this.auth,
      this.store,
      token,
      administrator ? 'admin' : undefined,
    )
    const id = String(payload.operationId)
    const path = `moto_sos/operaciones_administrativas/${id}`
    const digest = hash({ action, target, payload })
    const lease = randomUUID(),
      now = this.now()
    const outcome = await this.store.transaction<Operation>(path, (current) => {
      if (current) {
        if (current.digest !== digest || (!access.admin && current.actor_uid !== token.uid))
          return undefined
        if (current.estado === 'OK') return current
        if (current.estado === 'PROCESANDO' && (current.lease_until ?? 0) > now) return undefined
      }
      return {
        ...(current ?? {
          actor_uid: token.uid,
          action,
          target_uid: target,
          payload,
          digest,
          timestamp: now,
        }),
        estado: 'PROCESANDO',
        lease_id: lease,
        lease_until: now + 30000,
      }
    })
    const op = outcome.value
    if (!outcome.committed || !op || op.digest !== digest)
      throw new ServiceError(
        'aborted',
        'La operación ya está en curso o el identificador corresponde a otros datos.',
      )
    if (op.estado === 'OK') return
    if (op.lease_id !== lease)
      throw new ServiceError('aborted', 'Espera a que termine la operación anterior.')
    const save = async (stage: string, extra: Partial<Operation> = {}) => {
      Object.assign(op, extra, { stage })
      await this.store.set(path, { ...op })
    }
    try {
      await work(op, save)
      await this.store.set(`moto_sos/auditoria/${id}`, {
        timestamp: now,
        actor_uid: op.actor_uid,
        accion: action,
        resultado: 'OK',
        objetivo_uid: target,
        detalles: { operationId: id, reconciliado_por: token.uid },
      })
      await this.store.set(path, { ...op, estado: 'OK', stage: 'COMPLETADA', lease_until: 0 })
    } catch (error) {
      const code = error instanceof ServiceError ? error.code : 'internal'
      await this.store.set(path, { ...op, estado: 'ERROR', error: code, lease_until: 0 })
      await this.store.set(`moto_sos/auditoria/${id}`, {
        timestamp: now,
        actor_uid: op.actor_uid,
        accion: action,
        resultado: 'ERROR',
        objetivo_uid: target,
        detalles: { operationId: id, stage: op.stage ?? 'INICIO', code },
      })
      if (error instanceof ServiceError) throw error
      throw new ServiceError(
        'internal',
        `Operación interrumpida. Reintenta con el mismo identificador ${id}.`,
      )
    }
  }

  async createUser(token: ActorToken, input: unknown) {
    const data = parse(createSchema, input),
      uid = `motosos-${data.operationId}`
    await requirePermission(this.auth, this.store, token, 'admin')
    if (!(await this.store.get(`moto_sos/operaciones_administrativas/${data.operationId}`)))
      await this.rateLimit(token.uid, 'createUser', 10, 3600000)
    await this.operation(token, 'CREAR_USUARIO', uid, data, async (_op, save) => {
      await save('CREANDO_AUTH')
      try {
        const user = await this.auth.getUser(uid)
        if (user.email !== data.email)
          throw new ServiceError('already-exists', 'El identificador pertenece a otra cuenta.')
      } catch (error) {
        if (
          record(error).code !== 'auth/user-not-found' &&
          !(error instanceof ServiceError && error.code === 'not-found')
        )
          throw error
        await this.auth.createUser({
          uid,
          email: data.email,
          displayName: data.name,
          disabled: true,
          emailVerified: false,
        })
      }
      await this.store.set(`moto_sos/usuarios/${uid}`, {
        nombre: data.name,
        correo: data.email,
        rol: data.role,
        activo: data.active,
        permisos: data.permissions,
        fecha_creacion: this.now(),
        version_sesion: 0,
        acceso_bloqueado: true,
        operacion_pendiente: data.operationId,
      })
      await save('ASIGNANDO_PERMISOS')
      await this.auth.setCustomUserClaims(uid, claims(data.role, data.active, 0))
      await this.auth.updateUser(uid, { disabled: !data.active })
      await save('ACTIVANDO_PERFIL')
      await this.store.update({
        [`moto_sos/usuarios/${uid}/acceso_bloqueado`]: false,
        [`moto_sos/usuarios/${uid}/operacion_pendiente`]: null,
      })
    })
    let activationLink: string | undefined
    if (data.active) {
      try {
        activationLink = await this.auth.generatePasswordResetLink(data.email)
      } catch {
        /* The account is durable; access links can be regenerated separately. */
      }
    }
    return { uid, activationLink, operationId: data.operationId }
  }

  async listUsers(token: ActorToken, input: unknown) {
    await requirePermission(this.auth, this.store, token, 'admin')
    const data = parse(
      z.object({
        pageSize: z.number().int().min(1).max(100).default(50),
        pageToken: z.string().max(2048).optional(),
      }),
      input ?? {},
    )
    await this.rateLimit(token.uid, 'listUsers', 30, 60000)
    const page = await this.auth.listUsers(data.pageSize, data.pageToken)
    const users = await Promise.all(
      page.users.map(async (user) => {
        const profile = record(await this.store.get(`moto_sos/usuarios/${user.uid}`))
        const permissions = permissionSchema.safeParse(profile.permisos ?? {})
        const operation =
          typeof profile.operacion_pendiente === 'string'
            ? profile.operacion_pendiente
            : user.uid.startsWith('motosos-')
              ? user.uid.slice(8)
              : undefined
        const pending = operation
          ? record(await this.store.get(`moto_sos/operaciones_administrativas/${operation}`))
          : {}
        const blocked =
          profile.acceso_bloqueado === true || (pending.estado === 'ERROR' && !profile.activo)
        return {
          uid: user.uid,
          email: user.email ?? '',
          displayName: user.displayName ?? '',
          disabled: user.disabled,
          role: profile.rol === 'admin' ? ('admin' as const) : ('usuario' as const),
          active: profile.activo === true && !user.disabled && !blocked,
          blocked,
          pendingOperationId: pending.estado === 'ERROR' ? operation : undefined,
          permissions: permissions.success ? permissions.data : permissionSchema.parse({}),
          creationTime: user.metadata?.creationTime,
          lastSignInTime: user.metadata?.lastSignInTime,
        }
      }),
    )
    return { users, nextPageToken: page.pageToken }
  }

  async updateUserAccess(token: ActorToken, input: unknown) {
    const data = parse(accessSchema, input)
    await requirePermission(this.auth, this.store, token, 'admin')
    if (data.uid === token.uid && (!data.active || data.role !== 'admin'))
      throw new ServiceError(
        'failed-precondition',
        'No puedes revocar tu propia cuenta administrativa.',
      )
    if (!(await this.store.get(`moto_sos/operaciones_administrativas/${data.operationId}`)))
      await this.rateLimit(token.uid, 'updateUserAccess', 40, 3600000)
    await this.operation(token, 'ACTUALIZAR_ACCESO', data.uid, data, async (op, save) => {
      const path = `moto_sos/usuarios/${data.uid}`
      const profile = record(await this.store.get(path)) as Profile
      const self = data.uid === token.uid
      if (op.version === undefined)
        await save('PREPARANDO', { version: (profile.version_sesion ?? 0) + (self ? 0 : 1) })
      const version = op.version ?? 0
      const lock = await this.store.transaction<{ operationId: string }>(
        `moto_sos/bloqueos_acceso/${data.uid}`,
        (current) =>
          !current || current.operationId === data.operationId
            ? { operationId: data.operationId }
            : undefined,
      )
      if (!lock.committed)
        throw new ServiceError(
          'aborted',
          'Otra operación de acceso necesita reconciliación antes de continuar.',
        )
      try {
        if (!self)
          await this.store.update({
            [`${path}/acceso_bloqueado`]: true,
            [`${path}/version_sesion`]: version,
            [`${path}/operacion_pendiente`]: data.operationId,
          })
        await save('ACTUALIZANDO_AUTH')
        await this.auth.updateUser(data.uid, { disabled: !data.active })
        await this.auth.setCustomUserClaims(data.uid, claims(data.role, data.active, version))
        await save('ACTUALIZANDO_PERFIL')
        await this.store.update({
          [`${path}/rol`]: data.role,
          [`${path}/activo`]: data.active,
          [`${path}/permisos`]: data.permissions,
        })
        if (!self) {
          await save('REVOCANDO_SESIONES')
          await this.auth.revokeRefreshTokens(data.uid)
        }
        await save('FINALIZANDO')
        await this.store.update({
          [`${path}/acceso_bloqueado`]: false,
          [`${path}/operacion_pendiente`]: null,
          [`moto_sos/bloqueos_acceso/${data.uid}`]: null,
        })
      } catch (error) {
        if (!self) await this.store.update({ [`${path}/acceso_bloqueado`]: true })
        throw error
      }
    })
    return { ok: true, operationId: data.operationId }
  }

  async generateUserResetLink(token: ActorToken, input: unknown) {
    await requirePermission(this.auth, this.store, token, 'admin')
    const { uid } = parse(z.object({ uid: z.string().min(1).max(128) }), input)
    await this.rateLimit(token.uid, 'generateResetLink', 10, 3600000)
    const user = await this.auth.getUser(uid)
    if (!user.email) throw new ServiceError('failed-precondition', 'La cuenta no tiene correo.')
    const resetLink = await this.auth.generatePasswordResetLink(user.email)
    await this.store.set(`moto_sos/auditoria/${randomUUID()}`, {
      timestamp: this.now(),
      actor_uid: token.uid,
      accion: 'GENERAR_RESTABLECIMIENTO',
      resultado: 'OK',
      objetivo_uid: uid,
    })
    return { resetLink }
  }

  async updateOwnProfile(token: ActorToken, input: unknown) {
    const data = parse(z.object({ operationId, name: z.string().trim().min(2).max(80) }), input)
    await this.operation(
      token,
      'ACTUALIZAR_PERFIL_PROPIO',
      token.uid,
      data,
      async (_op, save) => {
        await save('ACTUALIZANDO_AUTH')
        await this.auth.updateUser(token.uid, { displayName: data.name })
        await save('ACTUALIZANDO_PERFIL')
        await this.store.set(`moto_sos/usuarios/${token.uid}/nombre`, data.name)
      },
      false,
    )
    return { ok: true, operationId: data.operationId }
  }

  async resumeAdminOperation(token: ActorToken, input: unknown): Promise<unknown> {
    await requirePermission(this.auth, this.store, token, 'admin')
    const { operationId: id } = parse(z.object({ operationId }), input)
    const op = record(await this.store.get(`moto_sos/operaciones_administrativas/${id}`))
    if (op.action === 'CREAR_USUARIO') return this.createUser(token, op.payload)
    if (op.action === 'ACTUALIZAR_ACCESO') return this.updateUserAccess(token, op.payload)
    throw new ServiceError(
      'failed-precondition',
      'Esta operación debe reintentarse desde su formulario original.',
    )
  }

  async sendDeviceCommand(token: ActorToken, input: unknown) {
    await requirePermission(this.auth, this.store, token, 'enviar_comandos')
    const data = parse(
      z.object({
        command: z.enum(['buzzer', 'vibrador', 'ventilador', 'cancelar']),
        value: z.enum(['ON', 'OFF']),
        idempotencyKey: z.uuid(),
        deviceId: z.literal('casco-principal').default('casco-principal'),
      }),
      input,
    )
    const now = this.now(),
      digest = hash({ uid: token.uid, command: data.command, value: data.value })
    const path = `moto_sos/solicitudes_comando/${token.uid}/${data.idempotencyKey}`
    const previous = record(await this.store.get(path))
    if (Object.keys(previous).length) {
      if (previous.comando !== data.command || previous.valor !== data.value)
        throw new ServiceError(
          'already-exists',
          'El identificador ya corresponde a otra solicitud.',
        )
      if (typeof previous.expira_en !== 'number' || previous.expira_en <= now)
        throw new ServiceError(
          'deadline-exceeded',
          'La solicitud original ya venció. No se reenviará.',
        )
      return { accepted: true, requestId: data.idempotencyKey, path, expiresAt: previous.expira_en }
    }
    if (data.command === 'cancelar') {
      const t = record(await this.store.get('moto_sos/telemetria_actual'))
      const prealertActive =
        t.estado_alerta === 'ALERTA_PENDIENTE' ||
        t.estado_emergencia === 'IMPACTO_DETECTADO' ||
        t.estado_emergencia === 'PREALERTA'
      const alreadyConfirmed =
        t.emergencia_confirmada === true ||
        t.estado_alerta === 'EMERGENCIA_CONFIRMADA' ||
        t.estado_emergencia === 'CONFIRMADA' ||
        t.estado_emergencia === 'NOTIFICADA'
      if (
        data.value !== 'ON' ||
        !prealertActive ||
        alreadyConfirmed ||
        typeof t.ultima_actualizacion !== 'number' ||
        !Number.isFinite(t.ultima_actualizacion) ||
        now - t.ultima_actualizacion > 15000 ||
        t.ultima_actualizacion > now + 5000
      )
        throw new ServiceError(
          'failed-precondition',
          'No existe una prealerta vigente para cancelar.',
        )
    }
    const admission = await this.store.transaction<Admission>(
      'moto_sos/admision_comandos/casco-principal',
      (current) => {
        const requests = Object.fromEntries(
          Object.entries(current?.requests ?? {}).filter(
            ([, request]) => request.timestamp > now - 60000,
          ),
        )
        const existing = requests[data.idempotencyKey]
        if (existing) return existing.digest === digest ? { requests } : undefined
        // Preserve the existing budget of 30/min per user; cap this single
        // prototype device at the same budget across all operators.
        if (
          Object.keys(requests).length >= 30 ||
          Object.values(requests).filter((r) => r.uid === token.uid).length >= 30
        )
          return undefined
        requests[data.idempotencyKey] = {
          uid: token.uid,
          timestamp: now,
          expira_en: now + 15000,
          digest,
        }
        return { requests }
      },
    )
    const ticket = admission.value?.requests[data.idempotencyKey]
    if (!admission.committed || !ticket || ticket.digest !== digest)
      throw new ServiceError(
        'resource-exhausted',
        'Se alcanzó el límite de solicitudes del usuario o del casco.',
      )
    if (ticket.expira_en <= this.now())
      throw new ServiceError('deadline-exceeded', 'La solicitud venció. No se reenviará.')
    await this.store.transaction(
      path,
      (current) =>
        current ?? {
          timestamp: ticket.timestamp,
          expira_en: ticket.expira_en,
          comando: data.command,
          valor: data.value,
          estado: 'PENDIENTE',
        },
    )
    return { accepted: true, requestId: data.idempotencyKey, path, expiresAt: ticket.expira_en }
  }

  async resolveEmergency(token: ActorToken, input: unknown) {
    await requirePermission(this.auth, this.store, token, 'admin')
    const data = parse(
      z.object({ eventId: z.string().regex(/^[\w-]{1,128}$/), operationId }),
      input,
    )
    const source = record(await this.store.get(`moto_sos/historico_accidentes/${data.eventId}`))
    if (source.tipo !== 'EMERGENCIA_CONFIRMADA')
      throw new ServiceError(
        'not-found',
        'No existe un incidente confirmado con ese identificador.',
      )
    await this.store.transaction(
      `moto_sos/resoluciones/${data.eventId}`,
      (current) =>
        current ?? {
          estado: 'RESUELTA',
          timestamp: this.now(),
          evento_id: data.eventId,
          actor_uid: token.uid,
          operationId: data.operationId,
        },
    )
    await projectEvent(this.store, data.eventId)
    await this.store.set(`moto_sos/auditoria/${data.operationId}`, {
      timestamp: this.now(),
      actor_uid: token.uid,
      accion: 'RESOLVER_INCIDENTE',
      resultado: 'OK',
      detalles: { eventId: data.eventId },
    })
    return { ok: true }
  }

  async evidence(token: ActorToken, eventId: string) {
    await requirePermission(this.auth, this.store, token, 'ver_camara')
    if (!/^[\w-]{1,128}$/.test(eventId))
      throw new ServiceError('invalid-argument', 'Identificador de evidencia inválido.')
    const wantsAnnotated = eventId.endsWith('_analizada')
    const baseId = wantsAnnotated ? eventId.slice(0, -'_analizada'.length) : eventId
    const event = record(await this.store.get(`moto_sos/historico_accidentes/${baseId}`)),
      photo = record(event.foto_storage)
    const expectedPath = `moto_sos/evidencias/${baseId}.jpg`
    if (photo.estado !== 'GUARDADO' || photo.ruta !== expectedPath)
      throw new ServiceError(
        'not-found',
        'No hay una fotografía segura disponible para este evento.',
      )
    const targetPath =
      wantsAnnotated && typeof event.foto_anotada_local === 'string' && event.foto_anotada_local
        ? `moto_sos/evidencias/${baseId}_analizada.jpg`
        : expectedPath
    return this.storage.download(targetPath, 12 * 1024 * 1024)
  }

  async getServiceStatus(token: ActorToken): Promise<BackendStatus> {
    const access = await requirePermission(this.auth, this.store, token)
    const [available, meta] = await Promise.all([
      this.storage.available().catch(() => false),
      this.store.get('moto_sos/vistas/meta'),
    ])
    return {
      checkedAt: this.now(),
      authenticated: true,
      administration: access.admin,
      commandAdmission: access.admin || access.profile.permisos?.enviar_comandos === true,
      projections: record(meta).completa === true,
      storage: {
        state: available ? 'reachable' : 'unavailable',
        detail: available
          ? this.storage.kind === 'local'
            ? 'Carpeta privada local alcanzable; cada fotografía requiere permiso y existencia.'
            : 'Bucket alcanzable; cada fotografía requiere permiso y existencia.'
          : 'Almacenamiento no disponible en este servidor.',
      },
      camera: {
        state: 'unconfigured',
        detail: 'No hay un gateway de vídeo configurado.',
        streaming: false,
      },
    }
  }
}

export type { Permissions }
