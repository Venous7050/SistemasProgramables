/*
 * PROYECTO: MotoSOS
 * MATERIA: Sistemas Programables
 * INTEGRANTES:
 * Alan Mauricio Martínez Coronado — 23240005
 * Emmanuel Alejandro García Silva — 23240007
 * Cristobal Guerrero Fernandez — 23240014
 * OBJETIVO: Presentar y gestionar el componente de interfaz Dashboard Page.
 */
import { Activity, Compass, HeartPulse, Thermometer, TriangleAlert } from 'lucide-react'
import { Link } from 'react-router-dom'
import { useMemo } from 'react'
import { LiveTelemetryChart } from '@/components/charts/LiveTelemetryChart'
import { HelmetVisualization } from '@/components/three/HelmetVisualization'
import type { HelmetComponentStatuses } from '@/components/three/helmetTypes'
import { Button } from '@/components/ui/Button'
import { Card } from '@/components/ui/Card'
import { MetricCard } from '@/components/ui/MetricCard'
import { PageHeader } from '@/components/ui/PageHeader'
import { emergencyTone, StatusBadge } from '@/components/ui/StatusBadge'
import { ShortId } from '@/components/ui/ShortId'
import { FeedbackBanner } from '@/components/ui/FeedbackBanner'
import { CopyText } from '@/components/ui/CopyText'
import { useEmergencyHistory } from '@/hooks/useEmergencyHistory'
import { useActiveIncident } from '@/hooks/useActiveIncident'
import { useGpsStatus } from '@/hooks/useGpsStatus'
import { usePwaInstall } from '@/hooks/usePwaInstall'
import { useTelemetry } from '@/hooks/useTelemetry'
import { useAuth } from '@/features/auth/AuthContext'
import { formatDateTime, formatLabel, formatRelative, formatValue } from '@/utils/formatters'
export function DashboardPage() {
  const telemetryState = useTelemetry(),
    history = useEmergencyHistory(50),
    incident = useActiveIncident(),
    gps = useGpsStatus(),
    pwa = usePwaInstall(),
    auth = useAuth()
  const { telemetry, state, stale, ageSeconds, firebaseConnected, validBpm, deviceConnected } =
    telemetryState
  const displayState = incident.event ? 'EMERGENCIA_CONFIRMADA' : state
  const can = auth.can
  const statuses = useMemo(() => {
    const statuses: HelmetComponentStatuses = {}
    if (telemetry) statuses.esp32 = stale ? 'Sin telemetría reciente' : 'Telemetría vigente'
    if (can('ver_ubicacion')) {
      statuses.gps = gps.classification === 'POSICION_ACTUAL' ? 'Señal disponible' : 'Sin señal GPS'
      statuses.antenna = statuses.gps
    }
    if (telemetry?.bpm !== undefined)
      statuses.max30102 = validBpm ? `${Math.round(validBpm)} BPM` : 'Sin lectura'
    if (telemetry?.temperatura !== undefined)
      statuses.temperature = `${telemetry.temperatura.toFixed(1)} °C reportados`
    if (telemetry?.fuerza_g !== undefined)
      statuses.mpu = `${telemetry.fuerza_g.toFixed(2)} G reportados`
    return statuses
  }, [telemetry, stale, validBpm, gps.classification, can])
  return (
    <div className="page">
      <PageHeader
        eyebrow="Centro de monitoreo"
        title="Estado del casco"
        description="Monitoreo biométrico y físico del conductor en tiempo real."
        actions={
          pwa.canInstall && !pwa.installed ? (
            <Button onClick={() => void pwa.install()}>Instalar aplicación</Button>
          ) : undefined
        }
      />
      {pwa.isIos && !pwa.installed && (
        <Card className="card-pad mb-4 text-sm">
          En iPhone: Safari → Compartir → Agregar a pantalla de inicio.
        </Card>
      )}
      {telemetryState.error && (
        <FeedbackBanner message={telemetryState.error} onRetry={telemetryState.retry} />
      )}
      {gps.bridgeError && <FeedbackBanner message={gps.bridgeError} />}
      {auth.can('ver_emergencias') && incident.error && (
        <FeedbackBanner message={incident.error} onRetry={incident.retry} />
      )}
      <Card
        className={`card-pad mb-4 ${displayState === 'EMERGENCIA_CONFIRMADA' ? 'critical-panel' : displayState === 'ALERTA_PENDIENTE' ? 'warning-panel' : ''}`}
      >
        <div className="flex flex-col justify-between gap-4 sm:flex-row sm:items-center">
          <div className="flex items-start gap-3">
            <span
              className={`rounded-xl bg-[var(--surface-2)] p-3 status-${emergencyTone(displayState)}`}
            >
              <TriangleAlert aria-hidden="true" />
            </span>
            <div>
              <p className="muted text-sm">Último estado de seguridad reportado</p>
              <div className="mt-2">
                <StatusBadge label={displayState} tone={emergencyTone(displayState)} />
              </div>
              <p className="muted mt-2 text-xs">
                {telemetry?.ultima_actualizacion
                  ? `${formatDateTime(telemetry.ultima_actualizacion)} · ${formatRelative(telemetry.ultima_actualizacion)}`
                  : 'Sin fecha válida de telemetría'}
              </p>
            </div>
          </div>
          <div className="flex flex-wrap gap-2">
            <StatusBadge
              label={firebaseConnected ? 'Firebase conectado' : 'Firebase sin conexión'}
              tone={firebaseConnected ? 'info' : 'neutral'}
            />
            <StatusBadge
              label={
                gps.bridgeFresh
                  ? 'Bridge conectado a MQTT'
                  : gps.bridge?.estado === 'SIN_MQTT'
                    ? 'Bridge sin MQTT'
                    : 'Bridge sin confirmación reciente'
              }
              tone={gps.bridgeFresh ? 'ok' : 'warning'}
            />
            <StatusBadge
              label={deviceConnected ? 'ESP32 conectado' : 'ESP32 sin confirmación reciente'}
              tone={deviceConnected ? 'ok' : 'warning'}
            />
            <StatusBadge
              label={stale ? 'ESP32 sin telemetría reciente' : 'Telemetría ESP32 vigente'}
              tone={stale ? 'warning' : 'ok'}
            />
          </div>
        </div>
        {displayState === 'EMERGENCIA_CONFIRMADA' && (
          <div className="mt-4 border-t border-[var(--line)] pt-4 text-sm">
            <strong>
              {incident.event
                ? 'Última emergencia sin resolución registrada'
                : 'Emergencia confirmada reportada por el casco'}
            </strong>
            <p className="muted mt-2">
              {stale
                ? 'No hay telemetría reciente. La pérdida de conexión no resuelve el incidente.'
                : 'Recibir nuevas lecturas no constituye una resolución del incidente.'}{' '}
              Una confirmación del casco no prueba que un servicio externo haya recibido una
              notificación.
            </p>
            {incident.event && (
              <div className="mt-3 flex flex-wrap items-center gap-3">
                <ShortId id={incident.event.id} />
                <span className="muted text-xs">
                  Confirmación: {formatDateTime(incident.event.timestamp)}
                </span>
                <Link
                  className="inline-flex min-h-10 items-center font-semibold text-[var(--cyan)]"
                  to={`/emergencias/${incident.event.id}`}
                >
                  Revisar incidente
                </Link>
              </div>
            )}
          </div>
        )}
        {ageSeconds !== null && (
          <p className="muted mt-3 text-xs">
            Última señal:{' '}
            {ageSeconds < 60 ? `${Math.round(ageSeconds)} s` : `${Math.floor(ageSeconds / 60)} min`}
            . Conexión y estado de seguridad se muestran por separado.
          </p>
        )}
      </Card>
      <div className="dashboard-metrics mb-4">
        <MetricCard
          label="Frecuencia cardiaca"
          value={formatValue(validBpm, 'BPM')}
          note={
            stale
              ? 'Última lectura recibida · telemetría desactualizada'
              : validBpm
                ? 'Lectura experimental del MAX30102'
                : 'Sin pulso válido reportado'
          }
          icon={HeartPulse}
          tone={validBpm ? 'critical' : 'neutral'}
        />
        <MetricCard
          label="Temperatura"
          value={formatValue(telemetry?.temperatura, '°C', 1)}
          note={stale ? 'Última lectura recibida' : 'Temperatura dentro del casco'}
          icon={Thermometer}
          tone="warning"
        />
        <MetricCard
          label="Fuerza resultante"
          value={formatValue(telemetry?.fuerza_g, 'G', 2)}
          note={
            stale
              ? 'Última lectura recibida · telemetría desactualizada'
              : 'Medición experimental; no diagnostica accidentes'
          }
          icon={Activity}
        />
      </div>
      {Boolean(telemetryState.invalidFields?.length) && (
        <p className="mb-4 text-sm text-[var(--amber)]" role="status">
          Se omitieron lecturas inválidas: {telemetryState.invalidFields.join(', ')}. Los demás
          sensores se conservan.
        </p>
      )}
      {auth.can('ver_ubicacion') && (
        <Card className="card-pad mb-4">
          <div className="flex flex-wrap items-start justify-between gap-3">
            <div>
              <p className="eyebrow flex items-center gap-2">
                <Compass size={15} />
                Ubicación autorizada
              </p>
              <div className="mt-2">
                <StatusBadge
                  label={gps.classification}
                  tone={gps.classification === 'POSICION_ACTUAL' ? 'ok' : 'warning'}
                />
              </div>
              {gps.position && (
                <div className="mt-2 flex flex-wrap items-center gap-3">
                  <p className="font-semibold">
                    {gps.position.lat.toFixed(6)}, {gps.position.lng.toFixed(6)}
                  </p>
                  <CopyText
                    value={`${gps.position.lat.toFixed(6)}, ${gps.position.lng.toFixed(6)}`}
                    label="Copiar coordenadas"
                  />
                </div>
              )}
              <p className="muted mt-2 text-xs">
                {gps.positionTimestamp
                  ? `Fix: ${formatDateTime(gps.positionTimestamp)} · ${formatRelative(gps.positionTimestamp)}`
                  : 'Esperando una posición GPS con fecha válida.'}
              </p>
            </div>
            <Link className="button button-secondary" to="/ubicacion">
              Ver mapa
            </Link>
          </div>
          {gps.error && (
            <div className="mt-3">
              <FeedbackBanner message={gps.error} onRetry={gps.retry} />
            </div>
          )}
        </Card>
      )}
      <div className="dashboard-grid mb-4">
        <Card className="card-pad dashboard-chart">
          <p className="eyebrow">Tendencia en sesión</p>
          <h2 className="mt-1 text-xl font-semibold">Telemetría recibida</h2>
          <LiveTelemetryChart telemetry={stale ? null : telemetry} />
        </Card>
        <Card className="dashboard-helmet overflow-hidden">
          <div className="card-pad border-b border-[var(--line)]">
            <p className="eyebrow">Representación operativa</p>
            <h2 className="mt-1 text-xl font-semibold">Sistema 3D del Casco Moto-SOS</h2>
            <p className="muted mt-2 text-sm">
              Explora los módulos y sus últimas lecturas autorizadas.
            </p>
          </div>
          <HelmetVisualization state={displayState} statuses={statuses} stale={stale} />
        </Card>
        <Card className="card-pad dashboard-events">
          <div className="mb-4 flex items-center justify-between gap-3">
            <div>
              <p className="eyebrow">Registro real</p>
              <h2 className="mt-1 text-xl font-semibold">Eventos recientes</h2>
            </div>
            {auth.can('ver_emergencias') && (
              <Link
                className="inline-flex min-h-10 items-center text-sm font-semibold text-[var(--cyan)]"
                to="/emergencias"
              >
                Ver historial
              </Link>
            )}
          </div>
          {history.loading ? (
            <div className="skeleton" />
          ) : history.error ? (
            <FeedbackBanner message={history.error} onRetry={history.retry} />
          ) : history.events.length === 0 ? (
            <p className="muted py-5 text-center text-sm">
              No hay eventos en la consulta autorizada.
            </p>
          ) : (
            <div className="grid gap-2">
              {history.events.slice(0, 3).map((event) => (
                <div
                  key={event.id}
                  className="flex flex-wrap items-center justify-between gap-3 rounded-xl border border-[var(--line)] bg-[var(--surface-2)] p-3"
                >
                  <div>
                    <Link
                      className="inline-flex min-h-10 items-center"
                      to={`/emergencias/${event.id}`}
                    >
                      <StatusBadge
                        label={event.tipo}
                        tone={event.tipo === 'EMERGENCIA_CONFIRMADA' ? 'critical' : 'info'}
                      />
                    </Link>
                    <p className="muted mt-1 text-xs">
                      {formatDateTime(event.timestamp || event.fecha_hora_local)}
                    </p>
                    <div className="mt-2">
                      <ShortId id={event.id} />
                    </div>
                  </div>
                  <StatusBadge
                    label={formatLabel(event.estado)}
                    tone={event.estado === 'NOTIFICADO' ? 'ok' : 'neutral'}
                  />
                </div>
              ))}
            </div>
          )}
        </Card>
      </div>
    </div>
  )
}
