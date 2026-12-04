/*
 * PROYECTO: MotoSOS
 * MATERIA: Sistemas Programables
 * INTEGRANTES:
 * Alan Mauricio Martínez Coronado — 23240005
 * Emmanuel Alejandro García Silva — 23240007
 * Cristobal Guerrero Fernandez — 23240014
 * OBJETIVO: Consultar y sincronizar el estado de use Device Commands en React.
 */
import { onValue, ref } from 'firebase/database'
import { useEffect, useRef, useState } from 'react'

import { getFirebaseServices } from '@/services/firebase/config'
import {
  commandErrorMessage,
  type CommandRequest,
  submitDeviceCommand,
} from '@/services/firebase/deviceCommands'
import type { CommandName, CommandValue } from '@/types/domain'

type BridgeStatus = { estado?: string; ultimo_latido?: number; version?: number }
export type ActuatorStatus = {
  actuador?: CommandName
  valor?: CommandValue
  estado?: 'RECIBIDO_ESP32' | 'EJECUTADO' | 'RECHAZADO'
  actualizado?: number
  recibido_en?: number
  ejecutado_en?: number
  confirmado_telemetria_en?: number
  salida_gpio?: boolean
  modo?: string
  motivo?: string
  confirmacion?: string
  request_id?: string
}
type ActiveRequest = {
  id: string
  command: CommandName
  value: CommandValue
  data: CommandRequest | null
  expiresAt?: number
  requestedAt: number
}

export function useDeviceCommands() {
  const [values, setValues] = useState<Partial<Record<CommandName, CommandValue>>>({})
  const [bridge, setBridge] = useState<BridgeStatus | null>(null)
  const [actuators, setActuators] = useState<Partial<Record<CommandName, ActuatorStatus>>>({})
  const [now, setNow] = useState(Date.now())
  const [active, setActive] = useState<ActiveRequest | null>(null)
  const [sending, setSending] = useState(false)
  const [error, setError] = useState<string | null>(null)
  const [accepted, setAccepted] = useState(false)
  const stopRequest = useRef<(() => void) | null>(null)
  const mounted = useRef(true)

  useEffect(() => {
    mounted.current = true
    const database = getFirebaseServices().database
    const onError = (e: Error) => setError(commandErrorMessage(e))
    const stopCommands = onValue(
      ref(database, 'moto_sos/comandos'),
      (snapshot) => {
        const data = snapshot.val() ?? {}
        const next: Partial<Record<CommandName, CommandValue>> = {}
        for (const name of ['buzzer', 'vibrador', 'ventilador', 'cancelar'] as CommandName[]) {
          if (data[name] === 'ON' || data[name] === 'OFF') next[name] = data[name]
        }
        setValues(next)
      },
      onError,
    )
    const stopBridge = onValue(
      ref(database, 'moto_sos/configuracion/control_bridge'),
      (snapshot) => setBridge(snapshot.val()),
      onError,
    )
    const stopActuators = onValue(
      ref(database, 'moto_sos/actuadores_estado'),
      (snapshot) => setActuators(snapshot.val() ?? {}),
      onError,
    )
    const timer = window.setInterval(() => setNow(Date.now()), 1000)
    return () => {
      mounted.current = false
      stopCommands()
      stopBridge()
      stopActuators()
      stopRequest.current?.()
      window.clearInterval(timer)
    }
  }, [])

  async function send(command: CommandName, value: CommandValue) {
    if (sending) return
    setSending(true)
    setError(null)
    setAccepted(false)
    const requestedAt = Date.now()
    setActive({ id: '', command, value, data: null, requestedAt })
    stopRequest.current?.()
    try {
      const request = await submitDeviceCommand(command, value)
      if (!mounted.current) return
      setAccepted(true)
      setActive({
        id: request.requestId,
        command,
        value,
        data: null,
        expiresAt: request.expiresAt,
        requestedAt,
      })
      stopRequest.current = onValue(
        ref(getFirebaseServices().database, request.path),
        (snapshot) => {
          const data = snapshot.val() as CommandRequest | null
          if (import.meta.env.DEV)
            console.debug('[MotoSOS controles] estado', {
              requestId: request.requestId,
              estado: data?.estado,
            })
          setActive({
            id: request.requestId,
            command,
            value,
            data,
            expiresAt: request.expiresAt,
            requestedAt,
          })
          if (data && !['PENDIENTE', 'PROCESANDO'].includes(data.estado)) setSending(false)
        },
        (listenerError) => {
          setError(commandErrorMessage(listenerError))
          setSending(false)
        },
      )
    } catch (e) {
      if (mounted.current) {
        setError(commandErrorMessage(e))
        setSending(false)
      }
    }
  }

  const requestExpired = Boolean(
    accepted &&
    active?.expiresAt &&
    active.expiresAt < now &&
    (!active.data || ['PENDIENTE', 'PROCESANDO'].includes(active.data.estado)),
  )
  useEffect(() => {
    if (requestExpired) setSending(false)
  }, [requestExpired])
  const bridgeFresh = Boolean(
    bridge?.ultimo_latido &&
    now - bridge.ultimo_latido < 16_000 &&
    bridge.ultimo_latido <= now + 5000,
  )
  // Un ACK solo se correlaciona con la solicitud activa cuando coincide su request_id.
  const stage = active?.data?.estado ?? (accepted ? 'SOLICITADO' : null)
  const candidateAck = active ? actuators[active.command] : undefined
  const activeAck =
    active?.id && candidateAck?.request_id === active.id ? candidateAck : undefined
  const ackTimedOut = Boolean(
    stage === 'PUBLICADO_MQTT' &&
      active &&
      !activeAck &&
      now - active.requestedAt > 8000,
  )
  return {
    values,
    actuators,
    bridge,
    bridgeFresh,
    active,
    activeAck,
    stage,
    accepted,
    sending: sending && !requestExpired,
    requestExpired,
    ackTimedOut,
    error,
    send,
  }
}
