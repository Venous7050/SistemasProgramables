/*
 * PROYECTO: MotoSOS
 * MATERIA: Sistemas Programables
 * INTEGRANTES:
 * Alan Mauricio Martínez Coronado — 23240005
 * Emmanuel Alejandro García Silva — 23240007
 * Cristobal Guerrero Fernandez — 23240014
 * OBJETIVO: Presentar y gestionar el componente de interfaz Hardware Control Card.
 */
import { LoaderCircle, type LucideIcon } from 'lucide-react'
import { Card } from './Card'
import { StatusBadge } from './StatusBadge'
import { ToggleSwitch } from './ToggleSwitch'
import type { ActuatorStatus } from '@/hooks/useDeviceCommands'
import { formatDateTime } from '@/utils/format'

export function HardwareControlCard({
  label,
  description,
  icon: Icon,
  requested,
  reported,
  mqttStage,
  espConnected = true,
  busy,
  disabled,
  onChange,
}: {
  label: string
  description: string
  icon: LucideIcon
  requested?: 'ON' | 'OFF'
  reported?: ActuatorStatus
  mqttStage?: string | null
  espConnected?: boolean
  busy: boolean
  disabled: boolean
  onChange: (value: 'ON' | 'OFF') => void
}) {
  const hasConfirmedGpio = typeof reported?.salida_gpio === 'boolean'
  const active = hasConfirmedGpio
    ? Boolean(reported?.salida_gpio)
    : espConnected === false
      ? false
      : requested === 'ON'
  const gpioLabel = hasConfirmedGpio ? (reported?.salida_gpio ? 'ON' : 'OFF') : 'Sin confirmar'
  const badgeLabel = hasConfirmedGpio
    ? `GPIO confirmado: ${gpioLabel}`
    : requested
      ? `Solicitado: ${requested} (sin confirmar)`
      : 'Sin solicitud'
  return (
    <Card
      className={`card-pad hardware-card ${active ? 'is-active' : ''} ${busy ? 'is-syncing' : ''}`}
    >
      <div className="flex items-start justify-between gap-3">
        <span className="rounded-xl bg-[var(--cyan-soft)] p-3 text-[var(--cyan)]">
          <Icon size={22} aria-hidden="true" />
        </span>
        <StatusBadge
          label={badgeLabel}
          tone={active ? (hasConfirmedGpio ? 'ok' : 'info') : 'neutral'}
        />
      </div>
      <h2 className="mt-5 text-lg font-semibold">{label}</h2>
      <p className="muted mt-1 min-h-12 text-sm leading-6">{description}</p>
      <div className="mt-7 flex items-center justify-between gap-3">
        <div>
          <p
            className={`flex items-center gap-2 text-sm font-semibold ${active ? 'text-[var(--cyan)]' : 'text-[var(--muted)]'}`}
          >
            <span className={`state-dot ${active ? 'is-info' : ''}`} aria-hidden="true" />
            {busy
              ? 'Sincronizando…'
              : hasConfirmedGpio
                ? `Estado físico (salida GPIO): ${gpioLabel}`
                : requested
                  ? `Solicitud: ${requested}`
                  : 'Sin solicitud'}
          </p>
          <p className="muted mt-1 flex items-center gap-1.5 text-[11px]">
            {busy && <LoaderCircle size={12} className="animate-spin" aria-hidden="true" />}
            <span>{busy ? 'Esperando confirmación' : 'Estado solicitado'}</span>
            {!busy && requested && <span>({requested})</span>}
          </p>
          {mqttStage && (
            <p className="muted mt-1 text-[11px]">Orden MQTT: {mqttStage}</p>
          )}
          {reported?.estado === 'EJECUTADO' && (
            <p className="mt-1 text-[11px] text-[var(--cyan)]">
              Estado aplicado al actuador (GPIO):{' '}
              {reported.salida_gpio === true
                ? 'ON'
                : reported.salida_gpio === false
                  ? 'OFF'
                  : 'sin lectura'}
              {reported.modo ? ` · Modo: ${reported.modo}` : ''}
            </p>
          )}
          {reported?.estado === 'RECIBIDO_ESP32' && (
            <p className="mt-1 text-[11px]">Orden recibida por ESP32: RECIBIDO_ESP32</p>
          )}
          {reported?.estado === 'RECHAZADO' && (
            <p className="mt-1 text-[11px] text-[var(--amber)]">
              Rechazado por el casco: {reported.motivo ?? 'seguridad'}
            </p>
          )}
          {reported && (
            <p className="muted mt-1 text-[11px]">
              Confirmación telemetría ({reported.confirmacion ?? 'SALIDA_GPIO'}):{' '}
              {formatDateTime(reported.confirmado_telemetria_en ?? reported.actualizado)}
              {reported.request_id ? ` · ID: ${reported.request_id.slice(0, 8)}` : ''}
            </p>
          )}
        </div>
        <ToggleSwitch
          checked={active}
          busy={busy}
          disabled={disabled}
          label={`${label}: solicitar ${active ? 'OFF' : 'ON'}`}
          onChange={(next) => onChange(next ? 'ON' : 'OFF')}
        />
      </div>
    </Card>
  )
}
