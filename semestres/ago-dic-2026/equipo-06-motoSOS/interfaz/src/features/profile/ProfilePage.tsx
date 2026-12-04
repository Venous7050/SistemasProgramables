/*
 * PROYECTO: MotoSOS
 * MATERIA: Sistemas Programables
 * INTEGRANTES:
 * Alan Mauricio Martínez Coronado — 23240005
 * Emmanuel Alejandro García Silva — 23240007
 * Cristobal Guerrero Fernandez — 23240014
 * OBJETIVO: Presentar y gestionar el componente de interfaz Profile Page.
 */
import { KeyRound, LogOut, Save, ShieldCheck, UserRound } from 'lucide-react'
import { updatePassword } from 'firebase/auth'
import { type FormEvent, useState, useRef } from 'react'

import { Button } from '@/components/ui/Button'
import { Card } from '@/components/ui/Card'
import { PageHeader } from '@/components/ui/PageHeader'
import { StatusBadge } from '@/components/ui/StatusBadge'
import { useAuth } from '@/features/auth/AuthContext'
import { adminService } from '@/services/admin'
import { permissionLabels } from '@/config/permissions'
import { useBackendStatus } from '@/hooks/useBackendStatus'
import type { Permission } from '../../../shared/contracts'
import { errorMessage, formatDateTime } from '@/utils/format'

export function ProfilePage() {
  const auth = useAuth()
  const [name, setName] = useState(auth.profile?.nombre || '')
  const [password, setPassword] = useState('')
  const [confirm, setConfirm] = useState('')
  const [busy, setBusy] = useState(false)
  const [message, setMessage] = useState<string | null>(null)
  const [error, setError] = useState<string | null>(null)
  const backend = useBackendStatus(),
    operation = useRef({ name: '', id: '' })

  async function saveName(event: FormEvent) {
    event.preventDefault()
    setBusy(true)
    setError(null)
    setMessage(null)
    try {
      if (operation.current.name !== name || !operation.current.id)
        operation.current = { name, id: crypto.randomUUID() }
      await adminService.profile(name, operation.current.id)
      operation.current = { name: '', id: '' }
      setMessage('Nombre actualizado.')
    } catch (saveError) {
      setError(errorMessage(saveError))
    } finally {
      setBusy(false)
    }
  }

  async function changePassword(event: FormEvent) {
    event.preventDefault()
    setError(null)
    setMessage(null)
    if (password.length < 12) {
      setError('La nueva contraseña debe tener al menos 12 caracteres.')
      return
    }
    if (password !== confirm) {
      setError('Las contraseñas no coinciden.')
      return
    }
    if (!auth.user) return
    setBusy(true)
    try {
      await updatePassword(auth.user, password)
      setPassword('')
      setConfirm('')
      setMessage('Contraseña actualizada.')
    } catch (changeError) {
      setError(
        errorMessage(changeError) +
          ' Si Firebase exige acceso reciente, cierra sesión y vuelve a entrar.',
      )
    } finally {
      setBusy(false)
    }
  }

  return (
    <div className="page">
      <PageHeader
        eyebrow="Cuenta"
        title="Mi perfil"
        description="Puedes cambiar tu nombre y contraseña. El rol y los permisos solo se administran mediante el backend autorizado."
        actions={
          <Button variant="danger" onClick={() => void auth.signOut()}>
            <LogOut size={17} /> Cerrar sesión
          </Button>
        }
      />
      {error && (
        <div
          className="mb-4 rounded-xl border border-red-400/30 bg-red-400/10 p-4 text-sm text-[var(--red)]"
          role="alert"
        >
          {error}
        </div>
      )}
      {message && (
        <div
          role="status"
          aria-live="polite"
          className="mb-4 rounded-xl border border-emerald-400/30 bg-emerald-400/10 p-4 text-sm text-[var(--green)]"
        >
          {message}
        </div>
      )}
      <div className="grid gap-4 lg:grid-cols-[.8fr_1.2fr]">
        <Card className="card-pad">
          <div className="flex items-center gap-4">
            <span className="flex h-16 w-16 items-center justify-center rounded-2xl bg-[var(--cyan-soft)] text-[var(--cyan)]">
              <UserRound size={30} />
            </span>
            <div>
              <h2 className="text-xl font-bold">{auth.profile?.nombre}</h2>
              <p className="muted text-sm">{auth.profile?.correo || auth.user?.email}</p>
            </div>
          </div>
          <dl className="mt-6 grid gap-3">
            <div className="rounded-xl bg-[var(--surface-2)] p-3">
              <dt className="muted text-xs font-bold uppercase">Rol</dt>
              <dd className="mt-1 flex items-center gap-2 font-semibold">
                <ShieldCheck size={16} />{' '}
                {auth.claims.admin ? 'Administrador' : 'Usuario autorizado'}
              </dd>
            </div>
            <div className="rounded-xl bg-[var(--surface-2)] p-3">
              <dt className="muted text-xs font-bold uppercase">Estado</dt>
              <dd className="mt-1">
                <StatusBadge
                  label={auth.profile?.activo ? 'ACTIVO' : 'INACTIVO'}
                  tone={auth.profile?.activo ? 'ok' : 'critical'}
                />
              </dd>
            </div>
            <div className="rounded-xl bg-[var(--surface-2)] p-3">
              <dt className="muted text-xs font-bold uppercase">Fecha de creación</dt>
              <dd className="mt-1 text-sm">{formatDateTime(auth.profile?.fecha_creacion)}</dd>
            </div>
          </dl>
          <div className="mt-5">
            <div className="muted mb-2 text-xs font-bold uppercase">Permisos efectivos</div>
            <div className="flex flex-wrap gap-2">
              {auth.profile &&
                Object.entries(auth.profile.permisos)
                  .filter(([, enabled]) => enabled)
                  .map(([key]) => (
                    <span
                      key={key}
                      className="rounded-lg border border-[var(--line)] px-2 py-1 text-xs"
                    >
                      {permissionLabels[key as Permission] || key}
                    </span>
                  ))}
            </div>
          </div>
        </Card>
        <div className="grid gap-4">
          <Card className="card-pad">
            <h2 className="text-xl font-bold">Nombre visible</h2>
            <label htmlFor="profile-name" className="muted mt-4 block text-sm">
              Nombre que verá tu equipo
            </label>
            {backend.error && (
              <p className="mt-2 text-sm text-[var(--amber)]">
                El cambio de nombre requiere un backend administrativo disponible.
              </p>
            )}
            <form className="mt-2 flex flex-col gap-3 sm:flex-row" onSubmit={saveName}>
              <input
                id="profile-name"
                className="input flex-1"
                minLength={2}
                maxLength={80}
                required
                value={name}
                onChange={(event) => setName(event.target.value)}
              />
              <Button type="submit" disabled={busy || backend.status?.administration !== true}>
                <Save size={17} /> Guardar
              </Button>
            </form>
          </Card>
          <Card className="card-pad">
            <div className="flex items-center gap-2">
              <KeyRound className="text-[var(--cyan)]" />
              <h2 className="text-xl font-bold">Cambiar contraseña</h2>
            </div>
            <p className="muted mt-2 text-sm">
              Usa al menos 12 caracteres. Firebase puede pedir que vuelvas a iniciar sesión antes de
              aceptar el cambio.
            </p>
            <form className="mt-4 grid gap-3" onSubmit={changePassword}>
              <div className="field">
                <label htmlFor="new-password">Nueva contraseña</label>
                <input
                  id="new-password"
                  className="input"
                  type="password"
                  autoComplete="new-password"
                  minLength={12}
                  required
                  value={password}
                  onChange={(event) => setPassword(event.target.value)}
                />
              </div>
              <div className="field">
                <label htmlFor="confirm-password">Confirmar contraseña</label>
                <input
                  id="confirm-password"
                  className="input"
                  type="password"
                  autoComplete="new-password"
                  required
                  value={confirm}
                  onChange={(event) => setConfirm(event.target.value)}
                />
              </div>
              <div>
                <Button type="submit" disabled={busy}>
                  Actualizar contraseña
                </Button>
              </div>
            </form>
          </Card>
        </div>
      </div>
    </div>
  )
}
