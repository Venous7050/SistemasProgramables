/*
 * PROYECTO: MotoSOS
 * MATERIA: Sistemas Programables
 * INTEGRANTES:
 * Alan Mauricio Martínez Coronado — 23240005
 * Emmanuel Alejandro García Silva — 23240007
 * Cristobal Guerrero Fernandez — 23240014
 * OBJETIVO: Presentar y gestionar el componente de interfaz Audit Page.
 */
import { ClipboardCheck, ShieldCheck } from 'lucide-react'

import { Card } from '@/components/ui/Card'
import { EmptyState } from '@/components/ui/EmptyState'
import { PageHeader } from '@/components/ui/PageHeader'
import { StatusBadge } from '@/components/ui/StatusBadge'
import { ShortId } from '@/components/ui/ShortId'
import { useAuth } from '@/features/auth/AuthContext'
import { formatCommandTarget, formatDateTime, formatLabel } from '@/utils/formatters'
import { useAuditLog } from '@/hooks/useAuditLog'

export function AuditPage() {
  const audit = useAuditLog()
  const auth = useAuth()
  return (
    <div className="page">
      <PageHeader
        eyebrow="Trazabilidad"
        title="Auditoría administrativa"
        description="Historial de operaciones verificadas, cambios de acceso y solicitudes de control."
      />
      <Card className="card-pad mb-4 flex items-start gap-3">
        <ShieldCheck className="mt-0.5 shrink-0 text-[var(--cyan)]" />
        <p className="muted text-sm leading-6">
          Este registro describe administración y solicitudes de comandos. No sustituye el histórico
          físico de emergencias del casco.
        </p>
      </Card>
      {audit.loading ? (
        <div className="grid gap-3">
          <div className="skeleton" />
          <div className="skeleton" />
        </div>
      ) : audit.error ? (
        <Card>
          <EmptyState title="Auditoría no disponible" message={audit.error} />
        </Card>
      ) : audit.entries.length === 0 ? (
        <Card>
          <EmptyState title="Sin registros" message="Todavía no existen operaciones auditadas." />
        </Card>
      ) : (
        <>
          <Card className="table-wrap hidden md:block">
            <table>
              <thead>
                <tr>
                  <th>Fecha</th>
                  <th>Acción</th>
                  <th>Actor</th>
                  <th>Resultado</th>
                  <th>Objetivo</th>
                </tr>
              </thead>
              <tbody>
                {audit.entries.map((entry) => (
                  <tr key={entry.id}>
                    <td className="whitespace-nowrap text-sm">{formatDateTime(entry.timestamp)}</td>
                    <td>
                      <span className="inline-flex items-center gap-2 font-semibold">
                        <ClipboardCheck size={15} className="text-[var(--cyan)]" />{' '}
                        {formatLabel(entry.accion || 'Sin tipo')}
                      </span>
                    </td>
                    <td className="text-sm">
                      <div>
                        {entry.actor_uid === auth.user?.uid
                          ? `${auth.profile?.nombre || 'Tu cuenta'} (${auth.claims.admin ? 'Admin' : 'Usuario'})`
                          : entry.actor_email || 'Cuenta autorizada'}
                      </div>
                      {entry.actor_uid && (
                        <div className="mt-1">
                          <ShortId id={entry.actor_uid} />
                        </div>
                      )}
                    </td>
                    <td>
                      <StatusBadge
                        label={entry.resultado || 'DESCONOCIDO'}
                        tone={entry.resultado === 'OK' ? 'ok' : 'warning'}
                      />
                    </td>
                    <td className="text-sm">
                      {formatCommandTarget(entry.detalles) ||
                        (entry.objetivo_uid ? <ShortId id={entry.objetivo_uid} /> : '—')}
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </Card>
          <div className="grid gap-3 md:hidden">
            {audit.entries.map((entry) => (
              <Card key={entry.id} className="card-pad">
                <div className="flex items-start justify-between gap-3">
                  <h2 className="text-sm font-semibold">
                    {formatLabel(entry.accion || 'Operación registrada')}
                  </h2>
                  <StatusBadge
                    label={entry.resultado || 'No disponible'}
                    tone={entry.resultado === 'OK' ? 'ok' : 'warning'}
                  />
                </div>
                <p className="muted mt-2 text-xs">{formatDateTime(entry.timestamp)}</p>
                <dl className="mt-4 grid grid-cols-2 gap-4 text-sm">
                  <div>
                    <dt className="muted text-xs">Realizado por</dt>
                    <dd className="mt-1 break-words">
                      {entry.actor_uid === auth.user?.uid
                        ? `${auth.profile?.nombre || 'Tu cuenta'} (${auth.claims.admin ? 'Admin' : 'Usuario'})`
                        : entry.actor_email || 'Cuenta autorizada'}
                    </dd>
                  </div>
                  <div>
                    <dt className="muted text-xs">Objetivo</dt>
                    <dd className="mt-1">
                      {formatCommandTarget(entry.detalles) ||
                        (entry.objetivo_uid ? <ShortId id={entry.objetivo_uid} /> : '—')}
                    </dd>
                  </div>
                </dl>
                <div className="mt-3">
                  <ShortId id={entry.id} />
                </div>
              </Card>
            ))}
          </div>
        </>
      )}
    </div>
  )
}
