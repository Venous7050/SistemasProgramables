/*
 * PROYECTO: MotoSOS
 * MATERIA: Sistemas Programables
 * INTEGRANTES:
 * Alan Mauricio Martínez Coronado — 23240005
 * Emmanuel Alejandro García Silva — 23240007
 * Cristobal Guerrero Fernandez — 23240014
 * OBJETIVO: Presentar y gestionar el componente de interfaz Emergencies Page.
 */
import { Filter, MapPin } from 'lucide-react'
import { useMemo, useState } from 'react'
import { Link } from 'react-router-dom'

import { Button } from '@/components/ui/Button'
import { Card } from '@/components/ui/Card'
import { EmptyState } from '@/components/ui/EmptyState'
import { FeedbackBanner } from '@/components/ui/FeedbackBanner'
import { PageHeader } from '@/components/ui/PageHeader'
import { StatusBadge } from '@/components/ui/StatusBadge'
import { ShortId } from '@/components/ui/ShortId'
import { formatDateTime, formatLabel, formatValue } from '@/utils/formatters'
import { useEmergencyHistory } from '@/hooks/useEmergencyHistory'

export function EmergenciesPage() {
  const history = useEmergencyHistory(25)
  const [type, setType] = useState('')
  const [state, setState] = useState('')
  const [gpsOnly, setGpsOnly] = useState(false)
  const [photoOnly, setPhotoOnly] = useState(false)
  const [aiOnly, setAiOnly] = useState(false)
  const [fromDate, setFromDate] = useState('')
  const [toDate, setToDate] = useState('')

  const filtered = useMemo(() => {
    const from = fromDate ? new Date(`${fromDate}T00:00:00`).getTime() : null
    const to = toDate ? new Date(`${toDate}T23:59:59.999`).getTime() : null
    return history.events.filter((event) => {
      const timestamp = event.timestamp || 0
      const hasPhoto = event.foto_storage?.estado === 'GUARDADO'
      const hasAi =
        event.analisis_ia &&
        !['PENDIENTE', 'SIN_FOTO', 'NO_DISPONIBLE'].includes(event.analisis_ia.estado || '')
      return (
        (!type || event.tipo === type) &&
        (!state || event.estado === state) &&
        (!gpsOnly || (event.latitud !== undefined && event.longitud !== undefined)) &&
        (!photoOnly || hasPhoto) &&
        (!aiOnly || hasAi) &&
        (!from || timestamp >= from) &&
        (!to || timestamp <= to)
      )
    })
  }, [history.events, type, state, gpsOnly, photoOnly, aiOnly, fromDate, toDate])

  const types = [...new Set(history.events.map((event) => event.tipo))]
  const states = [...new Set(history.events.map((event) => event.estado))]

  return (
    <div className="page">
      <PageHeader
        eyebrow="Historial real"
        title="Emergencias y simulacros"
        description="Historial de incidentes, alertas de impacto y simulacros."
      />

      <Card className="card-pad mb-4">
        <div className="mb-4 flex items-center gap-2 font-bold">
          <Filter size={18} className="text-[var(--cyan)]" /> Filtros
        </div>
        <div className="grid gap-3 sm:grid-cols-2 lg:grid-cols-4">
          <div className="field">
            <label htmlFor="type">Tipo</label>
            <select
              id="type"
              className="select"
              value={type}
              onChange={(event) => setType(event.target.value)}
            >
              <option value="">Todos</option>
              {types.map((value) => (
                <option key={value} value={value}>
                  {formatLabel(value)}
                </option>
              ))}
            </select>
          </div>
          <div className="field">
            <label htmlFor="event-state">Estado</label>
            <select
              id="event-state"
              className="select"
              value={state}
              onChange={(event) => setState(event.target.value)}
            >
              <option value="">Todos</option>
              {states.map((value) => (
                <option key={value} value={value}>
                  {formatLabel(value)}
                </option>
              ))}
            </select>
          </div>
          <div className="field">
            <label htmlFor="from-date">Desde</label>
            <input
              id="from-date"
              className="input"
              type="date"
              value={fromDate}
              onChange={(event) => setFromDate(event.target.value)}
            />
          </div>
          <div className="field">
            <label htmlFor="to-date">Hasta</label>
            <input
              id="to-date"
              className="input"
              type="date"
              value={toDate}
              onChange={(event) => setToDate(event.target.value)}
            />
          </div>
        </div>
        <div className="mt-4 flex flex-wrap gap-3 text-sm">
          <label className="flex min-h-11 items-center gap-2 rounded-xl border border-[var(--line)] px-3">
            <input
              type="checkbox"
              checked={gpsOnly}
              onChange={(event) => setGpsOnly(event.target.checked)}
            />{' '}
            Con GPS
          </label>
          <label className="flex min-h-11 items-center gap-2 rounded-xl border border-[var(--line)] px-3">
            <input
              type="checkbox"
              checked={photoOnly}
              onChange={(event) => setPhotoOnly(event.target.checked)}
            />{' '}
            Con fotografía segura
          </label>
          <label className="flex min-h-11 items-center gap-2 rounded-xl border border-[var(--line)] px-3">
            <input
              type="checkbox"
              checked={aiOnly}
              onChange={(event) => setAiOnly(event.target.checked)}
            />{' '}
            Con análisis IA
          </label>
        </div>
      </Card>
      <p className="muted mb-3 text-sm">
        Filtros sobre {history.loadedCount} registros cargados. Puedes continuar cargando páginas
        aunque este lote no tenga coincidencias.
      </p>

      {history.loading ? (
        <div className="grid gap-3">
          <div className="skeleton" />
          <div className="skeleton" />
          <div className="skeleton" />
        </div>
      ) : history.error ? (
        <FeedbackBanner message={history.error} onRetry={history.retry} />
      ) : filtered.length === 0 ? (
        <Card>
          <EmptyState
            title="Sin eventos para mostrar"
            message="No existen registros en el lote actual que coincidan con los filtros."
          />
        </Card>
      ) : (
        <>
          <div className="hidden md:block">
            <Card className="table-wrap">
              <table>
                <thead>
                  <tr>
                    <th>Fecha</th>
                    <th>Tipo</th>
                    <th>Estado</th>
                    <th>Sensores</th>
                    <th>Ubicación</th>
                    <th>IA</th>
                    <th />
                  </tr>
                </thead>
                <tbody>
                  {filtered.map((event) => (
                    <tr key={event.id}>
                      <td className="whitespace-nowrap text-sm">
                        {formatDateTime(event.timestamp || event.fecha_hora_local)}
                      </td>
                      <td>
                        <StatusBadge
                          label={event.tipo}
                          tone={event.tipo === 'EMERGENCIA_CONFIRMADA' ? 'critical' : 'info'}
                        />
                        <div className="mt-2">
                          <ShortId id={event.id} />
                        </div>
                      </td>
                      <td>
                        <StatusBadge
                          label={event.estado}
                          tone={
                            event.estado === 'NOTIFICADO'
                              ? 'ok'
                              : event.estado === 'PROCESANDO'
                                ? 'warning'
                                : 'neutral'
                          }
                        />
                      </td>
                      <td className="text-sm">
                        <div>{formatValue(event.fuerza_g_reportada, 'G', 2)}</div>
                        <div className="muted">
                          {formatValue(event.temperatura, '°C', 1)} ·{' '}
                          {event.bpm && event.bpm > 0 ? `${event.bpm} BPM` : 'BPM N/D'}
                        </div>
                      </td>
                      <td className="text-sm">
                        {event.latitud !== undefined && event.longitud !== undefined ? (
                          <StatusBadge
                            label={event.ubicacion_tipo || 'Disponible'}
                            icon={MapPin}
                            tone={event.ubicacion_tipo === 'GPS_ACTUAL' ? 'ok' : 'info'}
                            pulse={event.ubicacion_tipo === 'GPS_ACTUAL'}
                          />
                        ) : (
                          <span className="muted">No disponible</span>
                        )}
                      </td>
                      <td>
                        <StatusBadge
                          label={event.analisis_ia?.estado || 'NO DISPONIBLE'}
                          tone={event.analisis_ia?.estado === 'OK' ? 'ok' : 'neutral'}
                        />
                      </td>
                      <td>
                        <Link
                          to={`/emergencias/${event.id}`}
                          className="font-bold text-[var(--cyan)]"
                        >
                          Ver detalle
                        </Link>
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </Card>
          </div>
          <div className="grid gap-3 md:hidden">
            {filtered.map((event) => (
              <Card key={event.id} className="list-card">
                <div className="flex items-start justify-between gap-3">
                  <div>
                    <StatusBadge
                      label={event.tipo}
                      tone={event.tipo === 'EMERGENCIA_CONFIRMADA' ? 'critical' : 'info'}
                    />
                    <div className="muted mt-1 text-xs">{formatDateTime(event.timestamp)}</div>
                  </div>
                  <StatusBadge
                    label={event.estado}
                    tone={event.estado === 'NOTIFICADO' ? 'ok' : 'neutral'}
                  />
                </div>
                <div className="grid grid-cols-2 gap-2 text-sm">
                  <div className="rounded-lg bg-[var(--surface-2)] p-2">
                    {formatValue(event.fuerza_g_reportada, 'G', 2)}
                  </div>
                  <div className="rounded-lg bg-[var(--surface-2)] p-2">
                    <StatusBadge
                      label={event.ubicacion_tipo || 'Sin ubicación'}
                      icon={MapPin}
                      tone={event.ubicacion_tipo === 'GPS_ACTUAL' ? 'ok' : 'neutral'}
                    />
                  </div>
                </div>
                <div className="flex items-center justify-between gap-3">
                  <ShortId id={event.id} />
                  <Link
                    to={`/emergencias/${event.id}`}
                    className="text-sm font-semibold text-[var(--cyan)]"
                  >
                    Ver detalle
                  </Link>
                </div>
              </Card>
            ))}
          </div>
        </>
      )}
      {!history.error && (
        <div className="mt-5 flex justify-center">
          {history.mayHaveMore ? (
            <Button variant="secondary" disabled={history.loading} onClick={history.loadMore}>
              Cargar 25 registros anteriores
            </Button>
          ) : (
            !history.loading && (
              <p className="muted text-sm">
                {history.limitReached
                  ? 'Límite de 500 registros alcanzado. Usa una consulta del servidor para búsquedas más amplias.'
                  : 'No hay más registros en la consulta actual.'}
              </p>
            )
          )}
        </div>
      )}
    </div>
  )
}
