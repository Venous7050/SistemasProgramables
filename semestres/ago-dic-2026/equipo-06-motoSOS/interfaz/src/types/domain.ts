/*
 * PROYECTO: MotoSOS
 * MATERIA: Sistemas Programables
 * INTEGRANTES:
 * Alan Mauricio Martínez Coronado — 23240005
 * Emmanuel Alejandro García Silva — 23240007
 * Cristobal Guerrero Fernandez — 23240014
 * OBJETIVO: Implementar domain en Interfaz\src\types.
 */
import { z } from 'zod'
import { deniedPermissions } from '@/config/permissions'

function numeric(min = -Infinity, max = Infinity) {
  return z
    .preprocess((value) => {
      if (typeof value !== 'number' && typeof value !== 'string') return undefined
      if (typeof value === 'string' && !/^-?\d+(?:\.\d+)?$/.test(value.trim())) return undefined
      const number = Number(value)
      return Number.isFinite(number) ? number : undefined
    }, z.number().min(min).max(max).optional())
    .catch(undefined)
}
const finiteNumber = numeric()
export const timestampSchema = numeric(0)
  .refine((value) => value === undefined || value <= Date.now() + 5000)
  .catch(undefined)
export const latitudeSchema = numeric(-90, 90)
export const longitudeSchema = numeric(-180, 180)

const nullableString = z.preprocess(
  (value) => (typeof value === 'string' && value.trim() ? value.trim() : undefined),
  z.string().optional(),
)

export const permissionSchema = z.object({
  ver_telemetria: z.boolean().optional().default(false),
  ver_ubicacion: z.boolean().optional().default(false),
  ver_emergencias: z.boolean().optional().default(false),
  ver_camara: z.boolean().optional().default(false),
  ver_ia: z.boolean().optional().default(false),
  enviar_comandos: z.boolean().optional().default(false),
})

export type UserPermissions = z.infer<typeof permissionSchema>

export const userProfileSchema = z.object({
  uid: z.string().optional(),
  nombre: nullableString.default('Usuario'),
  correo: nullableString.default(''),
  rol: z.enum(['admin', 'usuario']).catch('usuario'),
  activo: z.boolean().catch(false),
  acceso_bloqueado: z.boolean().optional().default(false),
  version_sesion: numeric(0).default(0),
  revocado_en: timestampSchema,
  fecha_creacion: finiteNumber,
  ultimo_acceso: finiteNumber,
  permisos: permissionSchema.optional().default(deniedPermissions),
})

export type UserProfile = z.infer<typeof userProfileSchema>

export const gpsStateSchema = z
  .object({
    fix: z.boolean().optional(),
    estado: nullableString,
    satelites: finiteNumber,
    hdop: finiteNumber,
    calidad: finiteNumber,
    tipo_fix: finiteNumber,
    satelites_visibles: finiteNumber,
    satelites_en_uso: finiteNumber,
    pdop: finiteNumber,
    vdop: finiteNumber,
    fecha_hora_utc: nullableString,
    fecha_hora_fix_utc: nullableString,
    hora_utc: nullableString,
    estado_receptor: nullableString,
    edad_fix_seg: finiteNumber,
    recibe_nmea: z.boolean().optional(),
    recibe_uart: z.boolean().optional(),
    bytes_recibidos: finiteNumber,
    tramas: finiteNumber,
    checksum_invalidos: finiteNumber,
    ultima_latitud: latitudeSchema,
    ultima_longitud: longitudeSchema,
  })
  .passthrough()

export const emergencyStateSchema = z.enum([
  'NORMAL',
  'ALERTA_PENDIENTE',
  'EMERGENCIA_CONFIRMADA',
  'FALSA_ALARMA',
  'DESCONECTADO',
  'DESCONOCIDO',
])

export type EmergencyState = z.infer<typeof emergencyStateSchema>

export const telemetrySchema = z
  .object({
    fuerza_g: numeric(0, 1000),
    temperatura: numeric(-100, 200),
    bpm: numeric(0, 250),
    ubicacion: nullableString,
    latitud: latitudeSchema,
    longitud: longitudeSchema,
    gps_disponible: z.boolean().optional(),
    gps_estado: gpsStateSchema.optional().catch(undefined),
    gps_ultima_confirmacion: timestampSchema,
    gps_estado_actualizado: timestampSchema,
    estado_alerta: z.string().optional(),
    estado_emergencia: z.string().optional(),
    tiempo_restante_ms: numeric(0, 60000),
    prealerta_inicio_ms: timestampSchema,
    prealerta_expira_en: numeric(0),
    incidente_id: nullableString,
    ultimo_incidente_notificado: nullableString,
    emergencia_confirmada: z.boolean().optional(),
    ultima_actualizacion: timestampSchema,
    dispositivo_estado: nullableString,
    firmware_version: nullableString,
    dispositivo_ultima_confirmacion: timestampSchema,
  })
  .passthrough()

export type Telemetry = z.infer<typeof telemetrySchema>

export const plateCandidateSchema = z
  .object({
    texto: nullableString,
    formato: nullableString,
    confianza_ocr: finiteNumber,
    apariciones: finiteNumber,
    zonas: z.array(z.string()).optional(),
    verificada: z.boolean().optional().default(false),
  })
  .passthrough()

export const detectedObjectSchema = z
  .object({
    clase: nullableString,
    descripcion: nullableString,
    confianza: finiteNumber,
  })
  .passthrough()

export const aiAnalysisSchema = z
  .object({
    estado: nullableString.default('NO_DISPONIBLE'),
    objetos: z.array(detectedObjectSchema).optional().default([]),
    vehiculos: z.record(z.string(), z.number()).optional().default({}),
    entorno: z.record(z.string(), z.number()).optional().default({}),
    placas_candidatas: z.array(plateCandidateSchema).optional().default([]),
    placas_verificadas: z.boolean().optional().default(false),
    errores: z.array(z.string()).optional().default([]),
    aviso: nullableString,
  })
  .passthrough()

export const emergencyEventSchema = z
  .object({
    id: z.string(),
    timestamp: timestampSchema,
    fecha_hora_local: nullableString,
    tipo: nullableString.default('DESCONOCIDO'),
    estado: nullableString.default('DESCONOCIDO'),
    fuerza_g_reportada: finiteNumber,
    temperatura: finiteNumber,
    bpm: finiteNumber,
    latitud: latitudeSchema,
    longitud: longitudeSchema,
    edad_ubicacion_seg: finiteNumber,
    gps_estado: gpsStateSchema.optional(),
    ubicacion_tipo: nullableString,
    resolucion: z
      .object({
        estado: z.literal('RESUELTA'),
        timestamp: timestampSchema,
        evento_id: z.string().optional(),
      })
      .optional()
      .catch(undefined),
    foto_local: nullableString,
    foto_anotada_local: nullableString,
    foto_storage: z.record(z.string(), z.unknown()).optional(),
    analisis_ia: aiAnalysisSchema.optional(),
    telegram: z
      .object({
        mensaje: z.record(z.string(), z.unknown()).optional(),
        foto: z.record(z.string(), z.unknown()).optional(),
      })
      .optional(),
  })
  .passthrough()

export type EmergencyEvent = z.infer<typeof emergencyEventSchema>

export type CommandName = 'buzzer' | 'ventilador' | 'vibrador' | 'cancelar'
export type CommandValue = 'ON' | 'OFF'

export type AuditEntry = {
  id: string
  timestamp?: number
  actor_uid?: string
  actor_email?: string
  accion?: string
  resultado?: string
  objetivo_uid?: string
  detalles?: Record<string, unknown>
}
