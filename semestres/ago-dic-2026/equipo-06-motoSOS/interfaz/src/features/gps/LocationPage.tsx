/*
 * PROYECTO: MotoSOS
 * MATERIA: Sistemas Programables
 * INTEGRANTES:
 * Alan Mauricio Martínez Coronado — 23240005
 * Emmanuel Alejandro García Silva — 23240007
 * Cristobal Guerrero Fernandez — 23240014
 * OBJETIVO: Presentar y gestionar el componente de interfaz Location Page.
 */
import { Crosshair, ExternalLink, Navigation, Satellite } from 'lucide-react'

import { MapPanel } from '@/components/maps/MapPanel'
import { Button } from '@/components/ui/Button'
import { Card } from '@/components/ui/Card'
import { MetricCard } from '@/components/ui/MetricCard'
import { PageHeader } from '@/components/ui/PageHeader'
import { StatusBadge } from '@/components/ui/StatusBadge'
import { CopyText } from '@/components/ui/CopyText'
import { FeedbackBanner } from '@/components/ui/FeedbackBanner'
import { formatDateTime, formatGps, formatLabel, formatRelative } from '@/utils/formatters'
import { useGpsStatus } from '@/hooks/useGpsStatus'

export function LocationPage() {
  const gps = useGpsStatus()
  const mapsUrl = gps.position
    ? `https://www.google.com/maps?q=${gps.position.lat},${gps.position.lng}`
    : null
  const label = formatLabel(gps.classification)

  return (
    <div className="page">
      <PageHeader
        eyebrow="Geolocalización"
        title="Ubicación del dispositivo"
        description="La última posición conocida no se presenta como ubicación actual ni como lugar confirmado de un accidente."
        actions={
          mapsUrl ? (
            <a href={mapsUrl} target="_blank" rel="noreferrer">
              <Button variant="secondary">
                <ExternalLink size={17} /> Abrir Google Maps
              </Button>
            </a>
          ) : undefined
        }
      />
      {gps.error && <FeedbackBanner message={gps.error} onRetry={gps.retry} />}
      <div className="mb-4 flex flex-wrap gap-2">
        <StatusBadge
          label={gps.connectionState}
          tone={gps.connectionState === 'CONECTADO' ? 'ok' : 'warning'}
        />
        <StatusBadge
          label={gps.positionType === 'ACTUAL' ? 'GPS_ACTUAL' : gps.classification}
          tone={gps.positionType === 'ACTUAL' ? 'ok' : gps.position ? 'warning' : 'neutral'}
        />
        <StatusBadge
          label={
            gps.gpsState?.estado_receptor ??
            (gps.gpsState
              ? gps.gpsState.recibe_nmea
                ? 'BUSCANDO_SATELITES'
                : 'UART_SIN_DATOS'
              : 'Sin diagnóstico GPS reciente')
          }
          tone={gps.gpsState?.recibe_nmea ? 'info' : 'neutral'}
        />
      </div>
      <div className="grid-auto mb-4">
        <MetricCard
          label="Coordenadas"
          value={
            gps.position
              ? `${gps.position.lat.toFixed(6)}, ${gps.position.lng.toFixed(6)}`
              : 'No disponibles'
          }
          note={label}
          icon={Crosshair}
          tone={gps.position ? 'info' : 'neutral'}
          action={
            gps.position && (
              <CopyText
                value={`${gps.position.lat.toFixed(6)}, ${gps.position.lng.toFixed(6)}`}
                label="Copia rápida"
              />
            )
          }
        />
        <MetricCard
          label="Satélites visibles / en uso"
          value={
            gps.gpsState?.satelites_visibles !== undefined ||
            gps.gpsState?.satelites_en_uso !== undefined
              ? `${gps.gpsState?.satelites_visibles ?? '—'} / ${gps.gpsState?.satelites_en_uso ?? gps.gpsState?.satelites ?? '—'}`
              : 'Sin lectura'
          }
          note={`Tipo de fix: ${gps.gpsState?.tipo_fix ?? 'sin lectura'}`}
          icon={Satellite}
          tone={gps.gpsState?.fix ? 'ok' : 'neutral'}
        />
        <MetricCard
          label="Satélites"
          value={
            gps.gpsState?.satelites !== undefined ? String(gps.gpsState.satelites) : 'Sin lectura'
          }
          note={formatGps(gps.gpsState?.estado, gps.gpsState?.fix)}
          icon={Satellite}
          tone={gps.gpsState?.fix ? 'ok' : 'neutral'}
        />
        <MetricCard
          label="Calidad HDOP"
          value={gps.gpsState?.hdop !== undefined ? gps.gpsState.hdop.toFixed(1) : 'Sin lectura'}
          note="Un valor menor suele indicar mejor geometría"
          icon={Navigation}
        />
      </div>
      {gps.positionTimestamp && (
        <Card
          className={`card-pad mb-4 ${gps.positionType === 'ULTIMA_CONOCIDA' ? 'warning-panel' : ''}`}
        >
          <strong>{label}</strong>
          <p className="muted mt-1 text-sm">
            {formatDateTime(gps.positionTimestamp)} · {formatRelative(gps.positionTimestamp)}
          </p>
          {gps.positionType !== 'ACTUAL' && (
            <p className="mt-3 text-sm text-[var(--amber)]">
              El GPS actual no tiene una posición válida. Este punto es histórico y puede no
              corresponder al lugar del evento.
            </p>
          )}
          {gps.gpsState?.fecha_hora_utc && (
            <p className="muted mt-2 text-xs">Hora GPS UTC: {gps.gpsState.fecha_hora_utc}</p>
          )}
        </Card>
      )}
      <MapPanel position={gps.position} label={label} />
    </div>
  )
}
