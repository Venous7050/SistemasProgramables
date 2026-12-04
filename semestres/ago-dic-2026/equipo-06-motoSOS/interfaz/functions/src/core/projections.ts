/*
 * PROYECTO: MotoSOS
 * MATERIA: Sistemas Programables
 * INTEGRANTES:
 * Alan Mauricio Martínez Coronado — 23240005
 * Emmanuel Alejandro García Silva — 23240007
 * Cristobal Guerrero Fernandez — 23240014
 * OBJETIVO: Implementar projections en el backend Firebase Functions.
 */
import { record, type StorePort } from './ports.js'

const pick = (source: Record<string, unknown>, keys: string[]) =>
  Object.fromEntries(
    keys.filter((key) => source[key] !== undefined).map((key) => [key, source[key]]),
  )
export function telemetryProjection(value: unknown) {
  const source = record(value)
  return pick(source, [
    'ultima_actualizacion',
    'fuerza_g',
    'temperatura',
    'bpm',
    'estado_alerta',
    'estado_emergencia',
    'emergencia_confirmada',
    'tiempo_restante_ms',
    'prealerta_inicio_ms',
    'prealerta_expira_en',
    'incidente_id',
    'ultimo_incidente_notificado',
    'actuadores',
    'ventilador_activo',
    'ventilador_modo',
    'buzzer_activo',
    'buzzer_modo',
    'vibrador_activo',
    'vibrador_modo',
    'dispositivo_estado',
    'firmware_version',
    'dispositivo_ultima_confirmacion',
  ])
}
export function gpsProjection(value: unknown) {
  return pick(record(value), [
    'ultima_actualizacion',
    'latitud',
    'longitud',
    'gps_disponible',
    'gps_ultima_confirmacion',
    'gps_estado_actualizado',
    'gps_estado',
  ])
}
export function eventProjections(id: string, value: unknown, resolution?: unknown) {
  if (!value) return { base: null, location: null, analysis: null, photo: null, active: null }
  const source = record(value)
  const base = pick(source, [
    'timestamp',
    'fecha_hora_local',
    'tipo',
    'estado',
    'fuerza_g_reportada',
    'temperatura',
    'bpm',
  ])
  const resolved = record(resolution)
  if (resolved.estado === 'RESUELTA')
    base.resolucion = pick(resolved, ['estado', 'timestamp', 'evento_id'])
  const location = pick(source, [
    'timestamp',
    'latitud',
    'longitud',
    'ubicacion_tipo',
    'edad_ubicacion_seg',
    'gps_estado',
  ])
  const rawAnalysis = record(source.analisis_ia)
  const analysis = source.analisis_ia
    ? {
        timestamp: source.timestamp ?? 0,
        tipo: source.tipo ?? 'DESCONOCIDO',
        analisis_ia: pick(rawAnalysis, [
          'estado',
          'objetos',
          'vehiculos',
          'entorno',
          'placas_candidatas',
          'placas_verificadas',
          'aviso',
        ]),
      }
    : null
  const hasPhoto = Boolean(source.foto_storage || source.foto_local || source.foto_anotada_local)
  const photo = hasPhoto
    ? {
        timestamp: source.timestamp ?? 0,
        tipo: source.tipo ?? 'DESCONOCIDO',
        ...(source.foto_local !== undefined ? { foto_local: source.foto_local } : {}),
        ...(source.foto_anotada_local !== undefined
          ? { foto_anotada_local: source.foto_anotada_local }
          : {}),
        ...(source.foto_storage
          ? {
              foto_storage: pick(record(source.foto_storage), [
                'estado',
                'ruta',
                'origen',
                'archivo_local',
                'archivo_anotado_local',
                'size',
              ]),
            }
          : {}),
      }
    : null
  const active =
    source.tipo === 'EMERGENCIA_CONFIRMADA' && resolved.estado !== 'RESUELTA'
      ? { ...base, id }
      : null
  return { base, location, analysis, photo, active }
}
export async function projectEvent(store: StorePort, id: string) {
  const [source, resolution] = await Promise.all([
    store.get(`moto_sos/historico_accidentes/${id}`),
    store.get(`moto_sos/resoluciones/${id}`),
  ])
  const views = eventProjections(id, source, resolution)
  await store.update({
    [`moto_sos/vistas/emergencias/${id}`]: views.base,
    [`moto_sos/vistas/ubicaciones_eventos/${id}`]: views.location,
    [`moto_sos/vistas/analisis/${id}`]: views.analysis,
    [`moto_sos/vistas/fotografias/${id}`]: views.photo,
    [`moto_sos/vistas/incidentes_activos/${id}`]: views.active,
  })
  const photo = views.photo
  if (photo && record(photo.foto_storage).estado === 'GUARDADO')
    await store.transaction<Record<string, unknown>>(
      'moto_sos/vistas/ultima_fotografia',
      (current) =>
        !current || Number(photo.timestamp) > Number(current.timestamp)
          ? { ...photo, id }
          : current,
    )
}
export async function backfillViews(store: StorePort) {
  const [telemetry, location, events] = await Promise.all([
    store.get('moto_sos/telemetria_actual'),
    store.get('moto_sos/ubicacion_ultima_valida'),
    store.get('moto_sos/historico_accidentes'),
  ])
  await store.update({
    'moto_sos/vistas/telemetria': telemetryProjection(telemetry),
    'moto_sos/vistas/gps': gpsProjection(telemetry),
    'moto_sos/vistas/ultima_ubicacion': location ?? null,
  })
  for (const id of Object.keys(record(events))) await projectEvent(store, id)
  await store.set('moto_sos/vistas/meta', { version: 1, completa: true, completada_en: Date.now() })
}
