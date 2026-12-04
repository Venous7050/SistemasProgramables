/*
 * PROYECTO: MotoSOS
 * MATERIA: Sistemas Programables
 * INTEGRANTES:
 * Alan Mauricio Martínez Coronado — 23240005
 * Emmanuel Alejandro García Silva — 23240007
 * Cristobal Guerrero Fernandez — 23240014
 * OBJETIVO: Presentar y gestionar el componente de interfaz Emergency Detail Page.
 */
import { ArrowLeft, ExternalLink, ImageOff } from 'lucide-react'
import { Link, useParams } from 'react-router-dom'

import { MapPanel } from '@/components/maps/MapPanel'
import { Button } from '@/components/ui/Button'
import { Card } from '@/components/ui/Card'
import { EmptyState } from '@/components/ui/EmptyState'
import { LoadingScreen } from '@/components/ui/LoadingScreen'
import { PageHeader } from '@/components/ui/PageHeader'
import { StatusBadge } from '@/components/ui/StatusBadge'
import { ShortId } from '@/components/ui/ShortId'
import { formatDateTime, formatLabel, formatValue } from '@/utils/formatters'
import { FeedbackBanner } from '@/components/ui/FeedbackBanner'
import { useAuth } from '@/features/auth/AuthContext'
import { adminService } from '@/services/admin'
import { useBackendStatus } from '@/hooks/useBackendStatus'
import { useState } from 'react'
import { useEmergencyEvent } from '@/hooks/useEmergencyEvent'
import { useEvidenceObjectUrl } from '@/hooks/useEvidenceObjectUrl'

function recordState(record: Record<string, unknown> | undefined) {
  return typeof record?.estado === 'string' ? record.estado : 'NO DISPONIBLE'
}

export function EmergencyDetailPage() {
  const { id } = useParams()
  const { event, archival, loading, error, supplementErrors, retry } = useEmergencyEvent(id)
  const [showAnnotated, setShowAnnotated] = useState(true)
  const hasAnnotated = Boolean(event?.foto_anotada_local)
  const hasEvidence =
    event?.foto_storage?.estado === 'GUARDADO' ||
    Boolean(event?.foto_local) ||
    Boolean(event?.foto_anotada_local)
  const evidenceId =
    event?.id && hasAnnotated && showAnnotated ? `${event.id}_analizada` : event?.id
  const evidence = useEvidenceObjectUrl(evidenceId, hasEvidence)
  const auth = useAuth(),
    backend = useBackendStatus()
  const [resolving, setResolving] = useState(false),
    [resolutionMessage, setResolutionMessage] = useState<string | null>(null)
  if (loading) return <LoadingScreen label="Consultando evento…" />
  if (!event)
    return (
      <div className="page">
        <Card>
          <EmptyState
            title="Evento no disponible"
            message={error || 'El identificador no existe o no tienes permiso para consultarlo.'}
            action={
              <Link to="/emergencias">
                <Button variant="secondary">Volver</Button>
              </Link>
            }
          />
        </Card>
      </div>
    )

  const position =
    event.latitud !== undefined && event.longitud !== undefined
      ? { lat: event.latitud, lng: event.longitud }
      : null
  const mapsUrl = position ? `https://www.google.com/maps?q=${position.lat},${position.lng}` : null
  const ai = event.analisis_ia

  return (
    <div className="page">
      {archival?.estado === 'ARCHIVADO' && (
        <div className="mb-4 rounded-xl border border-[var(--line)] p-4 text-sm" role="status">
          Registro histórico archivado. Se conservan el original y sus evidencias; está excluido de
          los historiales operativos. Clasificación:{' '}
          {archival.clasificacion === 'PRUEBA_HISTORICA'
            ? 'prueba histórica'
            : 'histórico sin clasificar'}
          .
        </div>
      )}
      {supplementErrors.length > 0 && (
        <FeedbackBanner message={supplementErrors.join(' ')} onRetry={retry} />
      )}
      <PageHeader
        eyebrow="Detalle de evento"
        title="Detalle del incidente"
        description={formatDateTime(event.timestamp || event.fecha_hora_local)}
        actions={
          <Link to="/emergencias">
            <Button variant="secondary">
              <ArrowLeft size={17} /> Historial
            </Button>
          </Link>
        }
      />
      <div className="mb-4 flex flex-wrap gap-2">
        <StatusBadge
          label={event.tipo}
          tone={event.tipo === 'EMERGENCIA_CONFIRMADA' ? 'critical' : 'info'}
        />
        <ShortId id={event.id} />
        <StatusBadge label={event.estado} tone={event.estado === 'NOTIFICADO' ? 'ok' : 'warning'} />
        <StatusBadge
          label={event.ubicacion_tipo || 'SIN GPS'}
          tone={
            event.ubicacion_tipo === 'GPS_ACTUAL'
              ? 'ok'
              : event.ubicacion_tipo === 'ULTIMA_CONOCIDA'
                ? 'warning'
                : 'neutral'
          }
        />
        <StatusBadge
          label={`IA: ${formatLabel(ai?.estado)}`}
          tone={ai?.estado === 'OK' ? 'ok' : 'neutral'}
        />
      </div>
      {resolutionMessage && (
        <p className="mb-4 text-sm" role="status">
          {resolutionMessage}
        </p>
      )}
      {event.resolucion?.estado === 'RESUELTA' ? (
        <Card className="card-pad mb-4">
          <strong>Resolución administrativa registrada</strong>
          <p className="muted mt-1 text-sm">
            {formatDateTime(event.resolucion.timestamp)}. Este cierre no modifica los actuadores ni
            confirma el estado físico del casco.
          </p>
        </Card>
      ) : (
        event.tipo === 'EMERGENCIA_CONFIRMADA' &&
        auth.claims.admin && (
          <Card className="card-pad mb-4">
            <p className="mb-3 text-sm">
              Este incidente no tiene una resolución administrativa registrada. Resolverlo no envía
              órdenes al casco.
            </p>
            <Button
              disabled={resolving || !backend.status?.projections}
              onClick={async () => {
                setResolving(true)
                try {
                  await adminService.resolve(event.id, crypto.randomUUID())
                  setResolutionMessage('Resolución registrada. No se emitió ninguna orden física.')
                } catch {
                  setResolutionMessage(
                    'No se pudo registrar la resolución. El incidente permanece abierto.',
                  )
                } finally {
                  setResolving(false)
                }
              }}
            >
              Registrar resolución administrativa
            </Button>
          </Card>
        )
      )}

      <div className="grid gap-4 lg:grid-cols-3">
        <Card className="card-pad lg:col-span-2">
          <p className="eyebrow">Información registrada</p>
          <h2 className="mt-1 text-xl font-bold">Sensores y notificación</h2>
          <dl className="mt-5 grid gap-4 sm:grid-cols-2">
            {[
              ['Fecha y hora', formatDateTime(event.timestamp || event.fecha_hora_local)],
              ['Fuerza reportada', formatValue(event.fuerza_g_reportada, 'G', 2)],
              ['Temperatura', formatValue(event.temperatura, '°C', 1)],
              [
                'Frecuencia cardiaca',
                event.bpm && event.bpm > 0 ? `${event.bpm} BPM` : 'Sin lectura',
              ],
              ['GPS', event.gps_estado?.estado || 'No disponible'],
              [
                'Antigüedad de ubicación',
                event.edad_ubicacion_seg !== undefined
                  ? `${event.edad_ubicacion_seg} s`
                  : 'No disponible',
              ],
              ['Telegram: mensaje', recordState(event.telegram?.mensaje)],
              ['Telegram: foto', recordState(event.telegram?.foto)],
            ].map(([term, value]) => (
              <div key={term} className="rounded-xl bg-[var(--surface-2)] p-3">
                <dt className="muted text-xs font-bold uppercase tracking-wide">{term}</dt>
                <dd className="mt-1 font-semibold">{formatLabel(value)}</dd>
              </div>
            ))}
          </dl>
        </Card>

        <Card className="card-pad">
          <div className="flex flex-wrap items-center justify-between gap-2">
            <div>
              <p className="eyebrow">Evidencia</p>
              <h2 className="mt-1 text-xl font-bold">Fotografía privada</h2>
            </div>
            {hasAnnotated && (
              <Button variant="secondary" onClick={() => setShowAnnotated((prev) => !prev)}>
                {showAnnotated ? 'Ver original' : 'Ver analizada IA'}
              </Button>
            )}
          </div>
          <div className="mt-4 overflow-hidden rounded-xl bg-[var(--surface-2)]">
            {evidence.loading ? (
              <div className="skeleton h-64" />
            ) : evidence.url ? (
              <img
                src={evidence.url}
                alt="Evidencia del evento"
                className="h-64 w-full object-cover"
              />
            ) : (
              <div className="flex h-64 flex-col items-center justify-center gap-3 p-5 text-center">
                <ImageOff className="muted" />
                <p className="muted text-sm">
                  {hasEvidence
                    ? 'La evidencia existe, pero no pudo abrirse con los permisos actuales o la sesión requiere actualizarse.'
                    : 'No se capturó fotografía para este incidente (cámara desconectada en el momento del evento).'}
                </p>
              </div>
            )}
          </div>
          {evidence.error && <FeedbackBanner message={evidence.error} />}
          <dl className="mt-4 space-y-2 text-xs">
            <div className="flex justify-between gap-2">
              <dt className="muted font-semibold">Fecha y hora de captura:</dt>
              <dd>{formatDateTime(event.timestamp || event.fecha_hora_local)}</dd>
            </div>
            <div className="flex justify-between gap-2">
              <dt className="muted font-semibold">Estado de almacenamiento:</dt>
              <dd>
                {event.foto_storage?.estado === 'GUARDADO'
                  ? event.foto_storage?.origen === 'LOCAL_PRIVADO'
                    ? 'GUARDADO (Almacenamiento privado local)'
                    : 'GUARDADO (Cloud Storage)'
                  : recordState(event.foto_storage)}
              </dd>
            </div>
            <div className="flex justify-between gap-2">
              <dt className="muted font-semibold">Estado de análisis IA:</dt>
              <dd>{formatLabel(ai?.estado)}</dd>
            </div>
          </dl>
        </Card>
      </div>

      <Card className="card-pad my-4">
        <div className="flex flex-col justify-between gap-3 sm:flex-row sm:items-center">
          <div>
            <p className="eyebrow">Ubicación del evento</p>
            <h2 className="mt-1 text-xl font-bold">{event.ubicacion_tipo || 'No disponible'}</h2>
          </div>
          {mapsUrl && (
            <a href={mapsUrl} target="_blank" rel="noreferrer">
              <Button variant="secondary">
                <ExternalLink size={17} /> Google Maps
              </Button>
            </a>
          )}
        </div>
        {event.ubicacion_tipo === 'ULTIMA_CONOCIDA' && (
          <p className="mt-3 rounded-xl bg-amber-400/10 p-3 text-sm text-[var(--amber)]">
            Esta es la última ubicación conocida y no confirma el lugar del accidente.
          </p>
        )}
      </Card>
      <MapPanel
        position={position}
        label={formatLabel(event.ubicacion_tipo || 'Ubicación registrada')}
      />

      <Card className="card-pad mt-4">
        <p className="eyebrow">Análisis visual</p>
        <h2 className="mt-1 text-xl font-semibold">Detecciones del incidente</h2>
        {!ai ? (
          <p className="muted mt-4">No existe análisis de IA persistido para este evento.</p>
        ) : (
          <div className="mt-5 grid gap-5 lg:grid-cols-2">
            <div>
              <h3 className="font-bold">Objetos y vehículos detectados</h3>
              {ai.vehiculos && Object.keys(ai.vehiculos).length > 0 && (
                <div className="mt-2 flex flex-wrap gap-2">
                  {Object.entries(ai.vehiculos).map(([tipoVehiculo, cantidad]) => (
                    <StatusBadge
                      key={tipoVehiculo}
                      label={`${tipoVehiculo}: ${cantidad}`}
                      tone="info"
                    />
                  ))}
                </div>
              )}
              <div className="mt-3 grid gap-2">
                {ai.objetos.length ? (
                  ai.objetos.map((object, index) => (
                    <div
                      key={`${object.clase}-${index}`}
                      className="flex justify-between rounded-xl bg-[var(--surface-2)] p-3 text-sm"
                    >
                      <span>{object.descripcion || object.clase || 'Objeto'}</span>
                      <span className="muted">
                        {object.confianza !== undefined
                          ? `${Math.round(object.confianza * 100)}%`
                          : 'Sin confianza'}
                      </span>
                    </div>
                  ))
                ) : (
                  <p className="muted text-sm">Sin objetos registrados.</p>
                )}
              </div>
            </div>
            <div>
              <h3 className="font-bold">Matrículas candidatas OCR</h3>
              <div className="mt-3 grid gap-2">
                {ai.placas_candidatas.length ? (
                  ai.placas_candidatas.map((plate, index) => (
                    <div
                      key={`${plate.texto}-${index}`}
                      className="rounded-xl border border-[var(--line)] p-3"
                    >
                      <div className="flex justify-between gap-3">
                        <strong>{plate.texto || 'Texto no disponible'}</strong>
                        <StatusBadge label="NO VERIFICADA" tone="warning" />
                      </div>
                      <p className="muted mt-2 text-xs">
                        Confianza OCR:{' '}
                        {plate.confianza_ocr !== undefined
                          ? `${Math.round(plate.confianza_ocr * 100)}%`
                          : 'N/D'}
                      </p>
                    </div>
                  ))
                ) : (
                  <p className="muted text-sm">Sin candidatas registradas.</p>
                )}
              </div>
            </div>
          </div>
        )}
        <p className="muted mt-5 border-t border-[var(--line)] pt-4 text-xs">
          Los objetos visibles no quedan atribuidos como participantes del accidente. Las matrículas
          son candidatas y requieren verificación manual.
        </p>
      </Card>
    </div>
  )
}
