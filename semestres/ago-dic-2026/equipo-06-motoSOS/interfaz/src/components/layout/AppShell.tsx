/*
 * PROYECTO: MotoSOS
 * MATERIA: Sistemas Programables
 * INTEGRANTES:
 * Alan Mauricio Martínez Coronado — 23240005
 * Emmanuel Alejandro García Silva — 23240007
 * Cristobal Guerrero Fernandez — 23240014
 * OBJETIVO: Presentar y gestionar el componente de interfaz App Shell.
 */
import { Activity, Menu, ShieldCheck, X } from 'lucide-react'
import { useState, useEffect } from 'react'
import { NavLink, Outlet, useLocation, useNavigate } from 'react-router-dom'
import { useAuth } from '@/features/auth/AuthContext'
import { visibleNavigation } from '@/config/navigation'
import { Dialog } from '@/components/ui/Dialog'
import { Brand } from './Brand'
import { OfflineBanner } from './OfflineBanner'
import { ThemeToggle } from './ThemeToggle'

function Navigation({ onNavigate }: { onNavigate?: () => void }) {
  const { claims, can } = useAuth()
  return (
    <nav className="grid gap-1" aria-label="Navegación principal">
      {visibleNavigation(claims.admin, can).map(({ to, label, icon: Icon }) => (
        <NavLink
          key={to}
          to={to}
          onClick={onNavigate}
          className={({ isActive }) => `nav-item ${isActive ? 'active' : ''}`}
        >
          <Icon size={19} aria-hidden="true" />
          {label}
        </NavLink>
      ))}
    </nav>
  )
}
export function AppShell() {
  const [drawerOpen, setDrawerOpen] = useState(false),
    { profile, claims, can } = useAuth()
  const location = useLocation(),
    navigate = useNavigate()
  useEffect(() => {
    const media = window.matchMedia('(min-width:920px)')
    const close = () => {
      if (media.matches) setDrawerOpen(false)
    }
    media.addEventListener('change', close)
    return () => media.removeEventListener('change', close)
  }, [])
  const bottom = visibleNavigation(claims.admin, can).filter(
    (item) => 'bottom' in item && item.bottom,
  )
  const notice = (location.state as { accessNotice?: string } | null)?.accessNotice
  return (
    <div className="app-shell">
      <OfflineBanner />
      <aside className="sidebar">
        <Brand />
        <div className="my-6 h-px bg-[var(--line)]" />
        <div className="mb-2 flex items-center gap-2 px-3 text-xs font-semibold tracking-wide text-[var(--muted)] uppercase">
          <Activity size={14} aria-hidden="true" />
          Operación
        </div>
        <div className="sidebar-nav">
          <Navigation />
        </div>
        <div className="mt-5 border-t border-[var(--line)] pt-4">
          <div className="flex items-center gap-2">
            <span className="flex h-9 w-9 items-center justify-center rounded-full bg-[var(--cyan-soft)] text-sm font-bold text-[var(--cyan)]">
              {(profile?.nombre || 'U').slice(0, 1).toUpperCase()}
            </span>
            <div className="min-w-0 flex-1">
              <div className="truncate text-[13px] font-semibold">
                {profile?.nombre || 'Usuario'}
              </div>
              <div className="muted flex items-center gap-1 text-xs">
                {claims.admin && <ShieldCheck size={12} />}{' '}
                {claims.admin ? 'Administrador' : 'Autorizado'}
              </div>
            </div>
            <ThemeToggle />
          </div>
        </div>
      </aside>
      <header className="mobile-header">
        <Brand compact />
        <div className="flex gap-2">
          <ThemeToggle />
          <button
            type="button"
            className="button button-secondary !min-h-10 !w-10 !p-0"
            onClick={() => setDrawerOpen(true)}
            aria-label="Abrir menú"
            aria-expanded={drawerOpen}
          >
            <Menu size={20} />
          </button>
        </div>
      </header>
      <Dialog
        open={drawerOpen}
        title="Navegación"
        onClose={() => setDrawerOpen(false)}
        className="mobile-drawer"
      >
        <button
          type="button"
          className="button button-secondary mb-4"
          onClick={() => setDrawerOpen(false)}
          aria-label="Cerrar menú"
        >
          <X size={18} />
          Cerrar
        </button>
        <div className="card card-pad mb-4">
          <div className="font-semibold">{profile?.nombre || 'Usuario autorizado'}</div>
          <div className="muted break-all text-sm">{profile?.correo}</div>
        </div>
        <Navigation onNavigate={() => setDrawerOpen(false)} />
      </Dialog>
      <main className="main-content">
        {notice && (
          <div role="alert" className="feedback-banner mx-auto mb-4 max-w-[1240px]">
            <p className="flex-1 text-sm">{notice}</p>
            <button
              className="button button-secondary"
              onClick={() => navigate(location.pathname, { replace: true, state: null })}
            >
              Entendido
            </button>
          </div>
        )}
        <Outlet />
      </main>
      <nav
        className="mobile-bottom"
        aria-label="Navegación móvil"
        style={{ gridTemplateColumns: `repeat(${bottom.length + 1},1fr)` }}
      >
        {bottom.map(({ to, icon: Icon, ...item }) => (
          <NavLink
            key={to}
            to={to}
            className={({ isActive }) => `bottom-link ${isActive ? 'active' : ''}`}
          >
            <Icon size={20} aria-hidden="true" />
            {'bottom' in item ? item.bottom : item.label}
          </NavLink>
        ))}
        <button
          type="button"
          className="bottom-link"
          onClick={() => setDrawerOpen(true)}
          aria-haspopup="dialog"
        >
          <Menu size={20} aria-hidden="true" />
          Más
        </button>
      </nav>
    </div>
  )
}
