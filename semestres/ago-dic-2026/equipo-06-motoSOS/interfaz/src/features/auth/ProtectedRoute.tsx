/*
 * PROYECTO: MotoSOS
 * MATERIA: Sistemas Programables
 * INTEGRANTES:
 * Alan Mauricio Martínez Coronado — 23240005
 * Emmanuel Alejandro García Silva — 23240007
 * Cristobal Guerrero Fernandez — 23240014
 * OBJETIVO: Presentar y gestionar el componente de interfaz Protected Route.
 */
import { Navigate, Outlet, useLocation } from 'react-router-dom'

import { Button } from '@/components/ui/Button'
import { Card } from '@/components/ui/Card'
import { LoadingScreen } from '@/components/ui/LoadingScreen'
import { useOnlineStatus } from '@/hooks/useOnlineStatus'
import { useAuth } from '@/features/auth/AuthContext'
import { isFirebaseConfigured, missingFirebaseVariables } from '@/services/firebase/config'

export function ProtectedRoute() {
  const auth = useAuth()
  const location = useLocation()
  const online = useOnlineStatus()

  if (!isFirebaseConfigured) {
    return (
      <div className="flex min-h-screen items-center justify-center p-5">
        <Card className="card-pad w-full max-w-xl">
          <p className="eyebrow mb-2">Configuración pendiente</p>
          <h1 className="text-2xl font-bold">Conecta la aplicación al Firebase existente</h1>
          <p className="muted mt-3 leading-6">
            Copia <code>.env.example</code> como <code>.env.local</code> y completa la configuración
            pública de la app web de <strong>moto-sos-7b12e</strong>.
          </p>
          <div className="mt-4 rounded-xl bg-[var(--surface-2)] p-4 text-sm">
            Faltan: {missingFirebaseVariables.join(', ')}
          </div>
          <p className="muted mt-4 text-sm">
            No se usarán valores inventados ni credenciales del Admin SDK en el navegador.
          </p>
        </Card>
      </div>
    )
  }
  if (!online || (auth.error && auth.user))
    return (
      <main className="flex min-h-screen items-center justify-center p-5">
        <Card className="card-pad w-full max-w-lg" role="status">
          <p className="eyebrow">{online ? 'Verificación pendiente' : 'Sin conexión'}</p>
          <h1 className="mt-2 text-2xl font-bold">
            {online ? 'No pudimos validar tu sesión' : 'Conéctate para abrir el panel'}
          </h1>
          <p className="muted my-4 leading-6">
            {online
              ? auth.error
              : 'La aplicación está instalada, pero necesitamos conexión para verificar el perfil y los permisos. No se enviarán comandos offline.'}
          </p>
          <div className="flex flex-wrap gap-2">
            <Button disabled={!online} onClick={() => void auth.refreshSession()}>
              Reintentar verificación
            </Button>
            <Button variant="secondary" onClick={() => void auth.signOut()}>
              Cerrar sesión
            </Button>
          </div>
        </Card>
      </main>
    )
  if (auth.loading) return <LoadingScreen label="Verificando sesión y permisos…" />
  if (!auth.user) return <Navigate to="/login" replace state={{ from: location }} />
  if (!auth.profile?.activo || !auth.claims.active || !auth.claims.reader) {
    return (
      <div className="flex min-h-screen items-center justify-center p-5">
        <Card className="card-pad w-full max-w-lg text-center">
          <p className="eyebrow mb-2">Acceso suspendido</p>
          <h1 className="text-2xl font-bold">Tu cuenta no tiene acceso activo</h1>
          <p className="muted mt-3 mb-5 leading-6">
            Un administrador debe activar el perfil y sus permisos. Si el acceso cambió
            recientemente, renueva la sesión.
          </p>
          <div className="flex justify-center gap-2">
            <Button onClick={() => void auth.refreshSession()}>Renovar permisos</Button>
            <Button variant="secondary" onClick={() => void auth.signOut()}>
              Cerrar sesión
            </Button>
          </div>
        </Card>
      </div>
    )
  }
  return <Outlet />
}

export function AdminRoute() {
  const { claims } = useAuth()
  return claims.admin ? <Outlet /> : <Navigate to="/dashboard" replace />
}

export function PermissionRoute({
  permission,
}: {
  permission: Parameters<ReturnType<typeof useAuth>['can']>[0]
}) {
  const { can } = useAuth()
  return can(permission) ? (
    <Outlet />
  ) : (
    <Navigate
      to="/dashboard"
      replace
      state={{ accessNotice: 'Tu sesión ya no tiene permiso para esa sección.' }}
    />
  )
}
