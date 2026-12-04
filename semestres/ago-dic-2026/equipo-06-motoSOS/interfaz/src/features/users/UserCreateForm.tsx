/*
 * PROYECTO: MotoSOS
 * MATERIA: Sistemas Programables
 * INTEGRANTES:
 * Alan Mauricio Martínez Coronado — 23240005
 * Emmanuel Alejandro García Silva — 23240007
 * Cristobal Guerrero Fernandez — 23240014
 * OBJETIVO: Presentar y gestionar el componente de interfaz User Create Form.
 */
import { useState, type FormEvent } from 'react'
import { UserPlus } from 'lucide-react'
import { Card } from '@/components/ui/Card'
import { Button } from '@/components/ui/Button'
import { defaultNewUserPermissions } from '@/config/permissions'
import { PermissionEditor } from './PermissionEditor'
import type { Role, UserInput } from '../../../shared/contracts'
export function UserCreateForm({
  disabled,
  busy,
  onSubmit,
}: {
  disabled: boolean
  busy: boolean
  onSubmit: (input: Omit<UserInput, 'operationId'>) => Promise<boolean>
}) {
  const [name, setName] = useState(''),
    [email, setEmail] = useState(''),
    [role, setRole] = useState<Role>('usuario'),
    [active, setActive] = useState(true),
    [permissions, setPermissions] = useState(defaultNewUserPermissions)
  async function submit(event: FormEvent) {
    event.preventDefault()
    if (await onSubmit({ name, email, role, active, permissions })) {
      setName('')
      setEmail('')
      setRole('usuario')
      setActive(true)
      setPermissions(defaultNewUserPermissions)
    }
  }
  return (
    <Card className="card-pad mb-4">
      <h2 className="flex items-center gap-3 text-lg font-semibold">
        <UserPlus className="text-[var(--cyan)]" />
        Crear nuevo usuario
      </h2>
      <form onSubmit={submit} className="mt-5 grid gap-4">
        <fieldset disabled={disabled || busy} className="grid gap-4 sm:grid-cols-2 xl:grid-cols-4">
          <div className="field">
            <label htmlFor="new-name">Nombre</label>
            <input
              id="new-name"
              className="input"
              required
              minLength={2}
              maxLength={80}
              value={name}
              onChange={(e) => setName(e.target.value)}
              placeholder="Ej. Juan Pérez"
            />
          </div>
          <div className="field">
            <label htmlFor="new-email">Correo</label>
            <input
              id="new-email"
              className="input"
              type="email"
              required
              value={email}
              onChange={(e) => setEmail(e.target.value)}
              placeholder="correo@ejemplo.com"
            />
          </div>
          <div className="field">
            <label htmlFor="new-role">Rol</label>
            <select
              id="new-role"
              className="select"
              value={role}
              onChange={(e) => setRole(e.target.value as Role)}
            >
              <option value="usuario">Usuario autorizado</option>
              <option value="admin">Administrador</option>
            </select>
          </div>
          <div className="field">
            <label htmlFor="new-status">Estado inicial</label>
            <select
              id="new-status"
              className="select"
              value={String(active)}
              onChange={(e) => setActive(e.target.value === 'true')}
            >
              <option value="true">Activo</option>
              <option value="false">Inactivo</option>
            </select>
          </div>
        </fieldset>
        <PermissionEditor
          value={permissions}
          onChange={setPermissions}
          disabled={disabled || busy}
        />
        <div>
          <Button type="submit" disabled={disabled || busy}>
            {busy ? 'Creando cuenta…' : 'Crear cuenta y enlace de activación'}
          </Button>
        </div>
      </form>
    </Card>
  )
}
