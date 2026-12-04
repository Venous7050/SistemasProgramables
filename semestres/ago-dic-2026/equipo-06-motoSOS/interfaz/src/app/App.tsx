/*
 * PROYECTO: MotoSOS
 * MATERIA: Sistemas Programables
 * INTEGRANTES:
 * Alan Mauricio Martínez Coronado — 23240005
 * Emmanuel Alejandro García Silva — 23240007
 * Cristobal Guerrero Fernandez — 23240014
 * OBJETIVO: Implementar App en Interfaz\src\app.
 */
import { lazy, Suspense } from 'react'
import { Navigate, Route, Routes, Outlet } from 'react-router-dom'
import { navigation } from '@/config/navigation'

import { AppShell } from '@/components/layout/AppShell'
import { LoadingScreen } from '@/components/ui/LoadingScreen'
import { AdminRoute, PermissionRoute, ProtectedRoute } from '@/features/auth/ProtectedRoute'

import { NotFoundPage } from './NotFoundPage'

const LoginPage = lazy(() =>
  import('@/features/auth/LoginPage').then((module) => ({ default: module.LoginPage })),
)
const DashboardPage = lazy(() =>
  import('@/features/dashboard/DashboardPage').then((module) => ({
    default: module.DashboardPage,
  })),
)
const LocationPage = lazy(() =>
  import('@/features/gps/LocationPage').then((module) => ({ default: module.LocationPage })),
)
const EmergenciesPage = lazy(() =>
  import('@/features/emergencies/EmergenciesPage').then((module) => ({
    default: module.EmergenciesPage,
  })),
)
const EmergencyDetailPage = lazy(() =>
  import('@/features/emergencies/EmergencyDetailPage').then((module) => ({
    default: module.EmergencyDetailPage,
  })),
)
const CameraPage = lazy(() =>
  import('@/features/camera/CameraPage').then((module) => ({ default: module.CameraPage })),
)
const ArtificialIntelligencePage = lazy(() =>
  import('@/features/ai/ArtificialIntelligencePage').then((module) => ({
    default: module.ArtificialIntelligencePage,
  })),
)
const ControlsPage = lazy(() =>
  import('@/features/controls/ControlsPage').then((module) => ({ default: module.ControlsPage })),
)
const ProfilePage = lazy(() =>
  import('@/features/profile/ProfilePage').then((module) => ({ default: module.ProfilePage })),
)
const UsersPage = lazy(() =>
  import('@/features/users/UsersPage').then((module) => ({ default: module.UsersPage })),
)
const AuditPage = lazy(() =>
  import('@/features/audit/AuditPage').then((module) => ({ default: module.AuditPage })),
)
const SettingsPage = lazy(() =>
  import('@/features/settings/SettingsPage').then((module) => ({ default: module.SettingsPage })),
)

const pages: Record<string, React.ReactNode> = {
  dashboard: <DashboardPage />,
  location: <LocationPage />,
  emergencies: <EmergenciesPage />,
  camera: <CameraPage />,
  ai: <ArtificialIntelligencePage />,
  controls: <ControlsPage />,
  profile: <ProfilePage />,
  users: <UsersPage />,
  audit: <AuditPage />,
  settings: <SettingsPage />,
}
function FeatureGate({ item }: { item: (typeof navigation)[number] }) {
  if ('admin' in item && item.admin) return <AdminRoute />
  if ('permission' in item && item.permission)
    return <PermissionRoute permission={item.permission} />
  return <Outlet />
}
export function App() {
  return (
    <Suspense fallback={<LoadingScreen />}>
      <Routes>
        <Route path="/login" element={<LoginPage />} />
        <Route element={<ProtectedRoute />}>
          <Route element={<AppShell />}>
            <Route index element={<Navigate to="/dashboard" replace />} />
            {navigation.map((item) => (
              <Route key={item.id} element={<FeatureGate item={item} />}>
                <Route path={item.to} element={pages[item.id]} />
              </Route>
            ))}
            <Route
              element={<FeatureGate item={navigation.find((item) => item.id === 'emergencies')!} />}
            >
              <Route path="/emergencias/:id" element={<EmergencyDetailPage />} />
            </Route>
            <Route path="*" element={<NotFoundPage />} />
          </Route>
        </Route>
      </Routes>
    </Suspense>
  )
}
