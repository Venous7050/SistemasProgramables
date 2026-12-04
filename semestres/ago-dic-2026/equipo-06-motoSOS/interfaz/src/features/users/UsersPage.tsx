/*
 * PROYECTO: MotoSOS
 * MATERIA: Sistemas Programables
 * INTEGRANTES:
 * Alan Mauricio Martínez Coronado — 23240005
 * Emmanuel Alejandro García Silva — 23240007
 * Cristobal Guerrero Fernandez — 23240014
 * OBJETIVO: Presentar y gestionar el componente de interfaz Users Page.
 */
import { RefreshCw, Search } from 'lucide-react'
import { useState } from 'react'
import { Button } from '@/components/ui/Button'
import { Card } from '@/components/ui/Card'
import { PageHeader } from '@/components/ui/PageHeader'
import { FeedbackBanner } from '@/components/ui/FeedbackBanner'
import { EmptyState } from '@/components/ui/EmptyState'
import { CopyText } from '@/components/ui/CopyText'
import { useBackendStatus } from '@/hooks/useBackendStatus'
import { useUsers } from '@/hooks/useUsers'
import { useAuth } from '@/features/auth/AuthContext'
import { UserCreateForm } from './UserCreateForm'
import { UserList } from './UserList'
export function UsersPage() {
  const backend = useBackendStatus(),
    auth = useAuth(),
    enabled = backend.status?.administration === true
  const users = useUsers(enabled),
    [search, setSearch] = useState('')
  const filtered = users.users.filter((user) =>
    `${user.email} ${user.displayName}`.toLocaleLowerCase().includes(search.toLocaleLowerCase()),
  )
  return (
    <div className="page">
      <PageHeader
        eyebrow="Administración"
        title="Usuarios autorizados"
        description="Administra las cuentas y los permisos de tu equipo desde un servidor confiable."
        actions={
          <Button
            variant="secondary"
            disabled={users.loading || backend.loading}
            onClick={() => {
              backend.retry()
              if (enabled) void users.load()
            }}
          >
            <RefreshCw size={17} />
            Actualizar
          </Button>
        }
      />
      {backend.error && <FeedbackBanner message={backend.error} onRetry={backend.retry} />}
      {users.error && (
        <FeedbackBanner
          message={users.error}
          onRetry={() => void users.load()}
          context="accounts"
        />
      )}
      {users.message && (
        <p className="mb-4 text-sm text-[var(--green)]" role="status" aria-live="polite">
          {users.message}
        </p>
      )}
      {users.activationLink && (
        <Card className="card-pad mb-4">
          <h2 className="font-semibold">Enlace privado de acceso</h2>
          <p className="muted mt-2 text-sm">
            Comparte este enlace únicamente con el titular. Se conserva solo en esta pantalla.
          </p>
          <input
            className="input mt-3"
            aria-label="Enlace privado de acceso"
            readOnly
            value={users.activationLink}
          />
          <CopyText value={users.activationLink} label="Copiar enlace privado" />
        </Card>
      )}
      <UserCreateForm
        disabled={!enabled || users.busy !== null}
        busy={users.busy === 'create'}
        onSubmit={users.create}
      />
      <div className="mb-4 flex items-center gap-3 rounded-xl border border-[var(--line)] bg-[var(--surface)] px-4">
        <Search className="muted" size={18} />
        <label htmlFor="user-search" className="sr-only">
          Buscar usuarios por nombre o correo
        </label>
        <input
          id="user-search"
          className="input !border-0 !bg-transparent"
          value={search}
          onChange={(event) => setSearch(event.target.value)}
          placeholder="Buscar por nombre o correo"
        />
      </div>
      {backend.loading || users.loading ? (
        <div className="grid gap-3">
          <div className="skeleton" />
          <div className="skeleton" />
        </div>
      ) : enabled && !users.error && filtered.length === 0 ? (
        <Card>
          <EmptyState
            title="Sin coincidencias"
            message="No hay cuentas que coincidan entre las páginas cargadas."
          />
        </Card>
      ) : (
        <UserList
          users={filtered}
          busy={users.busy}
          currentUid={auth.user?.uid}
          onUpdate={users.update}
          onReset={users.reset}
          onResume={users.resume}
        />
      )}
      {users.hasMore && (
        <div className="mt-4">
          <Button
            variant="secondary"
            disabled={users.loading}
            onClick={() => void users.loadMore()}
          >
            Cargar más cuentas
          </Button>
          <p className="muted mt-2 text-sm">La búsqueda se aplica a las cuentas cargadas.</p>
        </div>
      )}
    </div>
  )
}
