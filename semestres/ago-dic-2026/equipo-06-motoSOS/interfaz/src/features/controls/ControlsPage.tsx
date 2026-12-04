/*
 * PROYECTO: MotoSOS
 * MATERIA: Sistemas Programables
 * INTEGRANTES:
 * Alan Mauricio Martínez Coronado — 23240005
 * Emmanuel Alejandro García Silva — 23240007
 * Cristobal Guerrero Fernandez — 23240014
 * OBJETIVO: Presentar y gestionar el componente de interfaz Controls Page.
 */
import { useEffect, useState } from 'react'
import { BellRing, Fan, Radio, Vibrate } from 'lucide-react'

import { Button } from '@/components/ui/Button'
import { Card } from '@/components/ui/Card'
import { PageHeader } from '@/components/ui/PageHeader'
import { StatusBadge } from '@/components/ui/StatusBadge'
import { HardwareControlCard } from '@/components/ui/HardwareControlCard'
import { ShortId } from '@/components/ui/ShortId'
import { formatCommandTarget } from '@/utils/formatters'
import { useAuth } from '@/features/auth/AuthContext'
import { useDeviceCommands } from '@/hooks/useDeviceCommands'
import { useOnlineStatus } from '@/hooks/useOnlineStatus'
import { useTelemetry } from '@/hooks/useTelemetry'

const controls = [
  {
    name: 'buzzer' as const,
    label: 'Buzzer',
    description: 'Alerta sonora del casco',
    icon: BellRing,
  },
  {
    name: 'vibrador' as const,
    label: 'Vibrador',
    description: 'Alerta háptica del casco',
    icon: Vibrate,
  },
  {
    name: 'ventilador' as const,
    label: 'Ventilador',
    description: 'ON/OFF prevalece 60 segundos; después vuelve al modo automático.',
    icon: Fan,
  },
]

export function ControlsPage() {
  const online = useOnlineStatus()
  const telemetry = useTelemetry()
  const auth = useAuth()
  const commands = useDeviceCommands()
  const [clockMs, setClockMs] = useState(() => Date.now())

  const rawEmergencyState = telemetry.telemetry?.estado_emergencia
  const fsmState =
    rawEmergencyState &&
    ['NORMAL', 'IMPACTO_DETECTADO', 'PREALERTA', 'CANCELADA', 'CONFIRMADA', 'NOTIFICADA'].includes(
      rawEmergencyState,
    )
      ? rawEmergencyState
      : telemetry.state === 'ALERTA_PENDIENTE'
        ? 'PREALERTA'
        : telemetry.state === 'FALSA_ALARMA'
          ? 'CANCELADA'
          : telemetry.state === 'EMERGENCIA_CONFIRMADA'
            ? 'CONFIRMADA'
            : 'NORMAL'

  const alreadyConfirmed =
    telemetry.telemetry?.emergencia_confirmada === true ||
    telemetry.state === 'EMERGENCIA_CONFIRMADA' ||
    fsmState === 'CONFIRMADA' ||
    fsmState === 'NOTIFICADA'

  const prealertActive =
    !alreadyConfirmed &&
    (telemetry.state === 'ALERTA_PENDIENTE' ||
      fsmState === 'IMPACTO_DETECTADO' ||
      fsmState === 'PREALERTA')

  useEffect(() => {
    if (!prealertActive) return
    const timer = window.setInterval(() => setClockMs(Date.now()), 200)
    return () => window.clearInterval(timer)
  }, [prealertActive])

  const expiraEn = telemetry.telemetry?.prealerta_expira_en
  const restanteMs =
    prealertActive && typeof expiraEn === 'number' && expiraEn > clockMs
      ? expiraEn - clockMs
      : prealertActive && typeof telemetry.telemetry?.tiempo_restante_ms === 'number'
        ? telemetry.telemetry.tiempo_restante_ms
        : null
  const remainingSeconds = restanteMs !== null ? Math.max(0, Math.ceil(restanteMs / 100) / 10) : null

  const allowed = auth.profile?.activo === true && auth.claims.active && auth.can('enviar_comandos')
  const connected = online && telemetry.firebaseConnected
  const disabled =
    !allowed ||
    !connected ||
    telemetry.stale ||
    commands.sending ||
    !commands.bridgeFresh ||
    commands.bridge?.estado !== 'CONECTADO'
  const canCancel = !disabled && !telemetry.stale && prealertActive
  const request = commands.active
  const state = request?.data?.estado
  const failed = state === 'ERROR' || state === 'RECHAZADO' || state === 'EXPIRADO'
  const published = state === 'PUBLICADO_MQTT'
  const activeAck = commands.activeAck
  const message =
    commands.error ??
    (commands.requestExpired
      ? 'Orden vencida: no recibimos confirmación a tiempo. No se reenviará automáticamente al reconectar.'
      : failed
        ? (request?.data?.mensaje ?? 'No se pudo publicar la solicitud.')
        : activeAck?.estado === 'EJECUTADO'
          ? `Confirmado por ESP32 (ID correlacionado): salida GPIO ${activeAck.salida_gpio ? 'ON' : 'OFF'} aplicada en el actuador.`
          : activeAck?.estado === 'RECHAZADO'
            ? `Orden rechazada por el casco: ${activeAck.motivo ?? 'prioridad de seguridad'}.`
            : activeAck?.estado === 'RECIBIDO_ESP32'
              ? 'RECIBIDO_ESP32: el casco recibió la orden MQTT y está aplicando el cambio.'
              : commands.ackTimedOut
                ? 'PUBLICADO_MQTT sin confirmación del ESP32 tras 8 s. Verifica que el casco esté encendido.'
                : published
                  ? 'PUBLICADO_MQTT: el broker aceptó la orden. Esperando confirmación de salida GPIO del ESP32.'
                  : commands.accepted
                    ? state === 'PROCESANDO'
                      ? 'Procesando la solicitud del control…'
                      : 'SOLICITADO: Realtime Database recibió la orden; esperando al Bridge.'
                    : commands.sending
                      ? 'Enviando solicitud…'
                      : null)

  return (
    <div className="page">
      <PageHeader
        eyebrow="Operación autorizada"
        title="Control remoto"
        description="Activa las alertas y ajusta la ventilación del casco."
      />
      <Card className="card-pad mb-4">
        <div className="flex flex-wrap items-center gap-2">
          <Radio size={18} className="mr-1 text-[var(--cyan)]" aria-hidden="true" />
          <StatusBadge
            label={connected ? 'Firebase conectado' : 'Sin conexión a Firebase'}
            tone={connected ? 'ok' : 'warning'}
          />
          <StatusBadge
            label={
              commands.bridgeFresh
                ? commands.bridge?.estado === 'CONECTADO'
                  ? 'Bridge y MQTT conectados'
                  : 'Bridge sin MQTT'
                : 'Bridge sin señal reciente'
            }
            tone={
              commands.bridgeFresh && commands.bridge?.estado === 'CONECTADO' ? 'ok' : 'warning'
            }
          />
          <StatusBadge
            label={telemetry.stale ? 'ESP32 sin telemetría reciente' : 'Telemetría ESP32 vigente'}
            tone={telemetry.stale ? 'neutral' : 'info'}
          />
        </div>
        <p className="muted mt-3 text-sm leading-6">
          Las órdenes ON/OFF indican la última solicitud registrada, no el estado físico del
          actuador. Cada solicitud vence en 15 segundos; no se reenvía al reconectar si ya venció.
        </p>
        {(telemetry.stale || !commands.bridgeFresh) && connected && (
          <p role="status" className="mt-3 text-sm text-[var(--amber)]">
            Los controles requieren telemetría y señal reciente del Bridge.
          </p>
        )}
      </Card>
      {commands.actuators.cancelar && (
        <p role="status" className="muted mt-3 text-sm">
          Último reporte de cancelación: {commands.actuators.cancelar.estado}. El protocolo ON/OFF
          no lo vincula con un UUID de solicitud.
        </p>
      )}
      {!allowed && (
        <p role="alert" className="mb-4 text-[var(--red)]">
          Permiso denegado: tu cuenta no puede enviar comandos.
        </p>
      )}
      {!connected && (
        <p role="status" className="mb-4 text-[var(--amber)]">
          Sin conexión. Los controles están deshabilitados.
        </p>
      )}
      {message && (
        <Card
          className={`card-pad mb-4 ${published ? 'border-emerald-400/30' : failed || commands.error || commands.requestExpired ? 'border-red-400/30' : 'border-[var(--cyan)]/30'}`}
        >
          <p role={failed || commands.error ? 'alert' : 'status'} className="text-sm leading-6">
            {message}
          </p>
          {request && (
            <div className="muted mt-2 flex flex-wrap items-center gap-2 text-xs">
              <span>{formatCommandTarget({ command: request.command, value: request.value })}</span>
              {request.id && <ShortId id={request.id} />}
            </div>
          )}
        </Card>
      )}
      <div className="grid gap-4 lg:grid-cols-3">
        {controls.map(({ name, label, description, icon: Icon }) => (
          <HardwareControlCard
            key={name}
            label={label}
            description={description}
            icon={Icon}
            requested={commands.values[name]}
            reported={commands.actuators[name]}
            mqttStage={commands.active?.command === name ? commands.stage : null}
            espConnected={!telemetry.stale}
            busy={commands.sending && commands.active?.command === name}
            disabled={disabled}
            onChange={(value) => void commands.send(name, value)}
          />
        ))}
      </div>
      <Card className={`card-pad mt-4 ${canCancel ? 'warning-panel' : ''}`}>
        <div className="flex flex-col justify-between gap-4 sm:flex-row sm:items-center">
          <div>
            <div className="flex flex-wrap items-center gap-2">
              <p className="eyebrow">Máquina de estados de emergencia</p>
              <StatusBadge
                label={`Estado: ${fsmState}`}
                tone={
                  alreadyConfirmed
                    ? 'critical'
                    : prealertActive
                      ? 'warning'
                      : fsmState === 'CANCELADA'
                        ? 'info'
                        : 'ok'
                }
              />
              {prealertActive && remainingSeconds !== null && (
                <StatusBadge
                  label={`Tiempo restante: ${remainingSeconds.toFixed(1)} s`}
                  tone="warning"
                />
              )}
            </div>
            <h2 className="mt-2 text-xl font-bold">Cancelar alerta pendiente</h2>
            <p className="muted mt-2 text-sm">
              {prealertActive
                ? `Prealerta activa. Puedes cancelar desde el botón físico del casco o desde este panel antes de que termine la cuenta regresiva${remainingSeconds !== null ? ` (${remainingSeconds.toFixed(1)} s)` : ''}.`
                : alreadyConfirmed
                  ? 'La etapa de prealerta terminó: el accidente ya fue confirmado y notificado. No puede cancelarse silenciosamente.'
                  : fsmState === 'CANCELADA'
                    ? 'La última prealerta fue cancelada oportunamente; no se enviaron notificaciones de accidente confirmado.'
                    : 'Disponible únicamente cuando existe una prealerta vigente (IMPACTO_DETECTADO / PREALERTA).'}
            </p>
          </div>
          <Button
            variant="danger"
            disabled={!canCancel}
            onClick={() => void commands.send('cancelar', 'ON')}
          >
            Cancelar prealerta
          </Button>
        </div>
      </Card>
    </div>
  )
}
