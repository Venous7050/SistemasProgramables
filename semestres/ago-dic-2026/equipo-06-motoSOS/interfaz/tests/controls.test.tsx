/*
 * PROYECTO: MotoSOS
 * MATERIA: Sistemas Programables
 * INTEGRANTES:
 * Alan Mauricio Martínez Coronado — 23240005
 * Emmanuel Alejandro García Silva — 23240007
 * Cristobal Guerrero Fernandez — 23240014
 * OBJETIVO: Verificar controls mediante pruebas automatizadas.
 */
import { render, screen } from '@testing-library/react'
import { describe, expect, it, vi } from 'vitest'

import { ControlsPage } from '@/features/controls/ControlsPage'

vi.mock('@/features/auth/AuthContext', () => ({
  useAuth: () => ({
    profile: { activo: true },
    claims: { active: true },
    can: () => true,
  }),
}))
vi.mock('@/hooks/useOnlineStatus', () => ({ useOnlineStatus: () => true }))
vi.mock('@/hooks/useTelemetry', () => ({
  useTelemetry: () => ({
    firebaseConnected: true,
    stale: false,
    state: 'NORMAL',
    telemetry: { emergencia_confirmada: false },
  }),
}))
vi.mock('@/hooks/useDeviceCommands', () => ({
  useDeviceCommands: () => ({
    values: { buzzer: 'OFF', vibrador: 'OFF', ventilador: 'OFF' },
    actuators: {},
    bridge: { estado: 'CONECTADO', ultimo_latido: Date.now(), version: 2 },
    bridgeFresh: true,
    active: null,
    activeAck: undefined,
    stage: null,
    accepted: false,
    sending: false,
    requestExpired: false,
    ackTimedOut: false,
    error: null,
    send: vi.fn(),
  }),
}))

describe('controles RTDB', () => {
  it('habilita actuadores con Firebase, Bridge y ESP32 vigentes sin depender de Functions', () => {
    render(<ControlsPage />)
    expect(screen.getByRole('switch', { name: 'Buzzer: solicitar ON' })).toBeEnabled()
    expect(screen.getByRole('switch', { name: 'Vibrador: solicitar ON' })).toBeEnabled()
    expect(screen.getByRole('switch', { name: 'Ventilador: solicitar ON' })).toBeEnabled()
  })
})
