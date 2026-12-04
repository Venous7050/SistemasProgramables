/*
 * PROYECTO: MotoSOS
 * MATERIA: Sistemas Programables
 * INTEGRANTES:
 * Alan Mauricio Martínez Coronado — 23240005
 * Emmanuel Alejandro García Silva — 23240007
 * Cristobal Guerrero Fernandez — 23240014
 * OBJETIVO: Presentar y gestionar el componente de interfaz User List.
 */
import { useId, useState } from 'react'
import { Card } from '@/components/ui/Card'
import { Button } from '@/components/ui/Button'
import { StatusBadge } from '@/components/ui/StatusBadge'
import { ShortId } from '@/components/ui/ShortId'
import { Dialog } from '@/components/ui/Dialog'
import { PermissionEditor } from './PermissionEditor'
import type { AccessInput, AdminUser, Role } from '../../../shared/contracts'
type Props = {
  users: AdminUser[]
  busy: string | null
  currentUid?: string
  onUpdate: (
    user: AdminUser,
    changes: Partial<Pick<AccessInput, 'role' | 'active' | 'permissions'>>,
  ) => Promise<boolean>
  onReset: (uid: string) => Promise<boolean>
  onResume: (id: string) => Promise<boolean>
}
function UserCard({ user, props }: { user: AdminUser; props: Props }) {
  const [role, setRole] = useState(user.role),
    [permissions, setPermissions] = useState(user.permissions),
    [confirm, setConfirm] = useState(false)
  const id = useId(),
    disabled = props.busy !== null
  return (
    <Card className="card-pad">
      <div className="flex flex-wrap items-start justify-between gap-3">
        <div>
          <h2 className="text-lg font-semibold">{user.displayName || user.email}</h2>
          <p className="muted mt-1 break-all text-sm">{user.email}</p>
          <div className="mt-2">
            <ShortId id={user.uid} />
          </div>
        </div>
        <div className="flex gap-2">
          <StatusBadge
            label={user.blocked ? 'Operación interrumpida' : user.active ? 'Activo' : 'Inactivo'}
            tone={user.blocked ? 'warning' : user.active ? 'ok' : 'neutral'}
          />
          <StatusBadge label={user.role} />
        </div>
      </div>
      {user.pendingOperationId ? (
        <div className="mt-4">
          <p className="muted mb-3 text-sm">
            El acceso permanece bloqueado hasta reconciliar la operación.
          </p>
          <Button disabled={disabled} onClick={() => void props.onResume(user.pendingOperationId!)}>
            Reintentar operación interrumpida
          </Button>
        </div>
      ) : (
        <form
          className="mt-4 grid gap-4"
          onSubmit={(event) => {
            event.preventDefault()
            void props.onUpdate(user, { role, permissions })
          }}
        >
          <div className="field max-w-xs">
            <label htmlFor={id}>Rol de {user.displayName || user.email}</label>
            <select
              id={id}
              className="select"
              value={role}
              disabled={disabled}
              onChange={(e) => setRole(e.target.value as Role)}
            >
              <option value="usuario" disabled={user.uid === props.currentUid}>
                Usuario autorizado
              </option>
              <option value="admin">Administrador</option>
            </select>
          </div>
          <PermissionEditor value={permissions} onChange={setPermissions} disabled={disabled} />
          <div className="flex flex-wrap gap-2">
            <Button type="submit" disabled={disabled}>
              Guardar acceso
            </Button>
            <Button
              type="button"
              variant="secondary"
              disabled={disabled}
              onClick={() => void props.onReset(user.uid)}
            >
              Generar enlace de recuperación
            </Button>
            <Button
              type="button"
              variant={user.active ? 'danger' : 'secondary'}
              disabled={disabled || user.uid === props.currentUid}
              onClick={() => setConfirm(true)}
            >
              {user.active ? 'Desactivar' : 'Activar'}
            </Button>
          </div>
        </form>
      )}
      <Dialog
        open={confirm}
        title={`${user.active ? 'Desactivar' : 'Activar'} cuenta`}
        onClose={() => setConfirm(false)}
      >
        <p className="muted mb-5 text-sm">
          {user.email}. El cambio se aplica al perfil y a sus sesiones. Las operaciones fallidas
          quedan identificadas para reintentar.
        </p>
        <div className="flex flex-wrap gap-2">
          <Button variant="secondary" onClick={() => setConfirm(false)}>
            Volver
          </Button>
          <Button
            variant={user.active ? 'danger' : 'primary'}
            disabled={disabled}
            onClick={async () => {
              if (await props.onUpdate(user, { active: !user.active })) setConfirm(false)
            }}
          >
            Confirmar {user.active ? 'desactivación' : 'activación'}
          </Button>
        </div>
      </Dialog>
    </Card>
  )
}
export function UserList(props: Props) {
  return (
    <div className="grid gap-4">
      {props.users.map((user) => (
        <UserCard
          key={`${user.uid}-${user.active}-${user.role}-${JSON.stringify(user.permissions)}`}
          user={user}
          props={props}
        />
      ))}
    </div>
  )
}
