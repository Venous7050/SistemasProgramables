/*
 * PROYECTO: MotoSOS
 * MATERIA: Sistemas Programables
 * INTEGRANTES:
 * Alan Mauricio Martínez Coronado — 23240005
 * Emmanuel Alejandro García Silva — 23240007
 * Cristobal Guerrero Fernandez — 23240014
 * OBJETIVO: Presentar y gestionar el componente de interfaz Artificial Intelligence Page.
 */
import { Bot, ScanSearch } from 'lucide-react'
import { Link } from 'react-router-dom'

import { Card } from '@/components/ui/Card'
import { EmptyState } from '@/components/ui/EmptyState'
import { FeedbackBanner } from '@/components/ui/FeedbackBanner'
import { useAuth } from '@/features/auth/AuthContext'
import { PageHeader } from '@/components/ui/PageHeader'
import { StatusBadge } from '@/components/ui/StatusBadge'
import { useEmergencyHistory } from '@/hooks/useEmergencyHistory'
import { formatDateTime } from '@/utils/format'
import { formatLabel } from '@/utils/formatters'

export function ArtificialIntelligencePage() {
  const history = useEmergencyHistory(40, 'analysis')
  const auth = useAuth()
  const analyzed = history.events.filter((event) => event.analisis_ia)
  return (
    <div className="page">
      <PageHeader
        eyebrow="Procesamiento externo"
        title="Inteligencia artificial"
        description="Detección automática de vehículos, entorno y matrículas en incidentes."
      />
      <Card className="card-pad mb-4 flex items-start gap-3">
        <Bot className="mt-1 shrink-0 text-[var(--cyan)]" />
        <p className="muted text-sm leading-6">
          Las detecciones describen contenido visible. No prueban que un vehículo, persona u objeto
          haya participado en un accidente; las matrículas son candidatas OCR no verificadas.
        </p>
      </Card>
      {history.loading ? (
        <div className="grid gap-3">
          <div className="skeleton" />
          <div className="skeleton" />
        </div>
      ) : history.error ? (
        <FeedbackBanner message={history.error} onRetry={history.retry} />
      ) : analyzed.length === 0 ? (
        <Card>
          <EmptyState
            title="Sin análisis disponibles"
            message="No hay resultados de IA persistidos en los eventos cargados."
          />
        </Card>
      ) : (
        <div className="grid gap-4 lg:grid-cols-2">
          {analyzed.map((event) => {
            const ai = event.analisis_ia!
            return (
              <div key={event.id}>
                <Card className="card-pad h-full transition-transform hover:-translate-y-0.5">
                  <div className="flex items-start justify-between gap-3">
                    <div className="flex items-center gap-3">
                      <span className="rounded-xl bg-[var(--cyan-soft)] p-2 text-[var(--cyan)]">
                        <ScanSearch />
                      </span>
                      <div>
                        <h2 className="font-semibold">
                          {event.tipo === 'SIMULACRO'
                            ? 'Simulacro analizado'
                            : event.tipo === 'CAPTURA_MANUAL'
                              ? 'Captura manual analizada'
                              : event.tipo === 'EMERGENCIA_CONFIRMADA'
                                ? 'Incidente real analizado'
                                : 'Análisis de origen por confirmar'}
                        </h2>
                        <p className="mt-1 text-xs">{formatLabel(event.tipo)}</p>
                        <p className="muted mt-1 text-xs">{formatDateTime(event.timestamp)}</p>
                      </div>
                    </div>
                    <StatusBadge
                      label={ai.estado || 'DESCONOCIDO'}
                      tone={
                        ai.estado === 'OK' ? 'ok' : ai.estado === 'ERROR' ? 'critical' : 'warning'
                      }
                    />
                  </div>
                  <div className="mt-5 grid grid-cols-3 gap-2 text-center">
                    <div className="rounded-xl bg-[var(--surface-2)] p-3">
                      <div className="text-xl font-bold">
                        {Object.values(ai.vehiculos).reduce((a, b) => a + b, 0)}
                      </div>
                      <div className="muted text-xs">Vehículos</div>
                    </div>
                    <div className="rounded-xl bg-[var(--surface-2)] p-3">
                      <div className="text-xl font-bold">{ai.objetos.length}</div>
                      <div className="muted text-xs">Objetos</div>
                    </div>
                    <div className="rounded-xl bg-[var(--surface-2)] p-3">
                      <div className="text-xl font-bold">{ai.placas_candidatas.length}</div>
                      <div className="muted text-xs">Matrículas OCR</div>
                    </div>
                  </div>
                  {ai.placas_candidatas.length > 0 && (
                    <div className="mt-4">
                      <div className="muted mb-2 text-xs font-bold uppercase">
                        Candidatas no verificadas
                      </div>
                      <div className="flex flex-wrap gap-2">
                        {ai.placas_candidatas.map((plate, index) => (
                          <span
                            key={`${plate.texto}-${index}`}
                            className="rounded-lg border border-[var(--line)] px-2 py-1 text-sm"
                          >
                            {plate.texto}
                          </span>
                        ))}
                      </div>
                    </div>
                  )}
                  {auth.can('ver_emergencias') && (
                    <Link
                      className="mt-4 inline-flex min-h-10 items-center text-sm font-semibold text-[var(--cyan)]"
                      to={`/emergencias/${event.id}`}
                    >
                      Ver incidente
                    </Link>
                  )}
                </Card>
              </div>
            )
          })}
        </div>
      )}
      {history.mayHaveMore && (
        <button
          type="button"
          className="button button-secondary mt-4"
          onClick={history.loadMore}
          disabled={history.loading}
        >
          Cargar análisis anteriores
        </button>
      )}
    </div>
  )
}
