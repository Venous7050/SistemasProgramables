/*
 * PROYECTO: MotoSOS
 * MATERIA: Sistemas Programables
 * INTEGRANTES:
 * Alan Mauricio Martínez Coronado — 23240005
 * Emmanuel Alejandro García Silva — 23240007
 * Cristobal Guerrero Fernandez — 23240014
 * OBJETIVO: Verificar dashboard mediante pruebas automatizadas.
 */
import { render, screen } from '@testing-library/react'
import { MemoryRouter } from 'react-router-dom'
import { describe, expect, it, vi } from 'vitest'

import { DashboardPage } from '@/features/dashboard/DashboardPage'

vi.mock('@/hooks/useTelemetry', () => ({
  useTelemetry: () => ({
    telemetry: null,
    state: 'DESCONECTADO',
    stale: true,
    ageSeconds: null,
    firebaseConnected: true,
    validBpm: undefined,
  }),
}))
vi.mock('@/hooks/useEmergencyHistory', () => ({
  useEmergencyHistory: () => ({ events: [], loading: false, error: null }),
}))
vi.mock('@/features/auth/AuthContext', () => ({ useAuth: () => ({ can: () => false }) }))
vi.mock('@/hooks/useActiveIncident', () => ({ useActiveIncident: () => ({ event: null }) }))
vi.mock('@/hooks/useGpsStatus', () => ({ useGpsStatus: () => ({ classification: 'SIN_DATOS' }) }))
vi.mock('@/components/three/HelmetVisualization', () => ({ HelmetVisualization: () => null }))
vi.mock('@/hooks/usePwaInstall', () => ({
  usePwaInstall: () => ({ canInstall: false, installed: false, isIos: false }),
}))

describe('dashboard', () => {
  it('renderiza datos ausentes sin usar métricas ficticias', () => {
    render(
      <MemoryRouter>
        <DashboardPage />
      </MemoryRouter>,
    )
    expect(screen.getAllByText('Desconectado').length).toBeGreaterThan(0)
    expect(screen.getAllByText('Sin lectura').length).toBeGreaterThan(0)
    expect(screen.queryByText('75 BPM')).not.toBeInTheDocument()
    expect(screen.getByText('ESP32 sin telemetría reciente')).toBeInTheDocument()
  })
})
