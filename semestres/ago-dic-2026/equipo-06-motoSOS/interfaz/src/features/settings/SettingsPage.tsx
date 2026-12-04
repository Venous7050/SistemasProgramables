/*
 * PROYECTO: MotoSOS
 * MATERIA: Sistemas Programables
 * INTEGRANTES:
 * Alan Mauricio Martínez Coronado — 23240005
 * Emmanuel Alejandro García Silva — 23240007
 * Cristobal Guerrero Fernandez — 23240014
 * OBJETIVO: Presentar y gestionar el componente de interfaz Settings Page.
 */
import {
  CheckCircle2,
  CloudCog,
  Download,
  ExternalLink,
  ShieldCheck,
  Smartphone,
} from 'lucide-react'

import { Button } from '@/components/ui/Button'
import { Card } from '@/components/ui/Card'
import { PageHeader } from '@/components/ui/PageHeader'
import { StatusBadge } from '@/components/ui/StatusBadge'
import { usePwaInstall } from '@/hooks/usePwaInstall'
import { useBackendStatus } from '@/hooks/useBackendStatus'
import { useFirebaseConnection } from '@/hooks/useFirebaseConnection'
import { CameraConnectionSettings } from './CameraConnectionSettings'
import { useAuth } from '@/features/auth/AuthContext'
import { isFirebaseConfigured } from '@/services/firebase/config'

export function SettingsPage() {
  const pwa = usePwaInstall()
  const backend = useBackendStatus(),
    connected = useFirebaseConnection(),
    { can } = useAuth()
  const checks = [
    {
      label: 'Firebase Web SDK',
      ok: connected,
      detail: connected
        ? 'Conexión con Realtime Database confirmada'
        : isFirebaseConfigured
          ? 'Variables configuradas; conexión no confirmada'
          : 'Conexión pendiente de configurar',
    },
    {
      label: 'Backend autenticado',
      ok: backend.status?.authenticated === true,
      detail: backend.loading
        ? 'Verificando…'
        : (backend.error ??
          (backend.status?.authenticated
            ? 'Identidad y perfil vigente comprobados por el servidor'
            : 'Sin comprobar')),
    },
    {
      label: 'Evidencias privadas',
      ok:
        backend.status?.storage.state === 'reachable' ||
        backend.status?.storage.state === 'working',
      detail: backend.status?.storage.detail ?? 'Almacenamiento sin verificar',
    },
    {
      label: 'App Check',
      ok: false,
      detail: import.meta.env.VITE_FIREBASE_APPCHECK_SITE_KEY
        ? 'Proveedor configurado; emisión y enforcement pendientes de validación'
        : 'Sin configurar; enforcement pendiente de validación',
    },
    {
      label: 'Gateway de cámara',
      ok:
        backend.status?.camera.state === 'reachable' || backend.status?.camera.state === 'working',
      detail: !can('ver_camara')
        ? 'Sin permiso para comprobar cámara'
        : (backend.status?.camera.detail ?? 'Gateway sin verificar'),
    },
    {
      label: 'Aplicación instalada',
      ok: pwa.installed,
      detail: pwa.installed
        ? 'Ejecutándose en modo standalone'
        : pwa.canInstall
          ? 'Lista para instalar'
          : 'El navegador no ofreció instalación',
    },
  ]
  return (
    <div className="page">
      <PageHeader
        eyebrow="Sistema"
        title="Configuración"
        description="Consulta las conexiones del sistema y personaliza tu experiencia con MotoSOS."
      />
      <div className="grid gap-4 lg:grid-cols-2">
        <CameraConnectionSettings />
        <Card className="card-pad">
          <div className="flex items-center gap-3">
            <CloudCog className="text-[var(--cyan)]" />
            <h2 className="text-xl font-bold">Integraciones</h2>
          </div>
          <div className="mt-5 grid gap-3">
            {checks.map((check) => (
              <div
                key={check.label}
                className="flex items-start justify-between gap-4 rounded-xl bg-[var(--surface-2)] p-4"
              >
                <div>
                  <div className="font-bold">{check.label}</div>
                  <div className="muted mt-1 text-xs">{check.detail}</div>
                </div>
                <StatusBadge
                  label={check.ok ? 'VERIFICADO' : 'SIN VERIFICAR'}
                  tone={check.ok ? 'ok' : 'warning'}
                />
              </div>
            ))}
          </div>
          <Button
            variant="secondary"
            className="mt-4"
            disabled={backend.loading}
            onClick={() => {
              backend.retry()
            }}
          >
            Comprobar integraciones
          </Button>
          <p className="muted mt-3 text-xs">
            Comprobación de solo lectura.{' '}
            {backend.status?.checkedAt
              ? new Date(backend.status.checkedAt).toLocaleString('es-MX')
              : 'Sin respuesta del backend.'}
          </p>
        </Card>
        <Card className="card-pad">
          <div className="flex items-center gap-3">
            <Smartphone className="text-[var(--cyan)]" />
            <h2 className="text-xl font-bold">Instalación PWA</h2>
          </div>
          <div className="muted mt-4 grid gap-4 text-sm leading-6">
            <p>
              <strong className="text-[var(--text)]">Android y escritorio:</strong> usa el botón
              Instalar cuando tu navegador lo ofrezca.
            </p>
            <p>
              <strong className="text-[var(--text)]">iPhone:</strong> en Safari abre Compartir y
              selecciona “Agregar a pantalla de inicio”.
            </p>
            <p>
              La interfaz está disponible offline, pero Firebase, mapas, evidencias y comandos
              requieren conectividad real.
            </p>
          </div>
          {pwa.canInstall && !pwa.installed && (
            <Button className="mt-5" onClick={() => void pwa.install()}>
              <Download size={17} /> Instalar MotoSOS
            </Button>
          )}
        </Card>
        <Card className="card-pad lg:col-span-2">
          <div className="flex items-center gap-3">
            <ShieldCheck className="text-[var(--cyan)]" />
            <h2 className="text-xl font-semibold">Protección y disponibilidad</h2>
          </div>
          <div className="mt-5 grid gap-3 sm:grid-cols-2">
            <div className="rounded-xl bg-[var(--surface-2)] p-4">
              <CheckCircle2 className="mb-3 text-[var(--green)]" />
              <strong>Acceso protegido</strong>
              <p className="muted mt-2 text-sm">
                Tu cuenta y sus permisos determinan qué información puedes consultar y qué acciones
                puedes solicitar.
              </p>
            </div>
            <div className="rounded-xl bg-[var(--surface-2)] p-4">
              <ExternalLink className="mb-3 text-[var(--amber)]" />
              <strong>Disponibilidad del casco</strong>
              <p className="muted mt-2 text-sm">
                Mantén el casco conectado para recibir lecturas recientes. Una solicitud enviada no
                confirma por sí sola la respuesta física del dispositivo.
              </p>
            </div>
          </div>
        </Card>
      </div>
      <p className="muted text-xs">Versión: {import.meta.env.VITE_BUILD_ID || 'local'}</p>
    </div>
  )
}
