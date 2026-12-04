/*
 * PROYECTO: MotoSOS
 * MATERIA: Sistemas Programables
 * INTEGRANTES:
 * Alan Mauricio Martínez Coronado — 23240005
 * Emmanuel Alejandro García Silva — 23240007
 * Cristobal Guerrero Fernandez — 23240014
 * OBJETIVO: Verificar resource errors mediante pruebas automatizadas.
 */
import { render, screen } from '@testing-library/react'
import { MemoryRouter } from 'react-router-dom'
import { beforeEach, expect, it, vi } from 'vitest'
import { EmergenciesPage } from '@/features/emergencies/EmergenciesPage'
import { useEmergencyEvent } from '@/hooks/useEmergencyEvent'
const state = vi.hoisted(() => ({ error: null as string | null, value: null as unknown }))
vi.mock('@/features/auth/AuthContext', () => ({ useAuth: () => ({ can: () => false }) }))
vi.mock('@/hooks/useRealtimeResource', () => ({
  useRealtimeResource: () => ({
    value: state.value,
    loading: false,
    error: state.error,
    status: state.error ? 'forbidden' : 'empty',
    retry: vi.fn(),
  }),
}))
vi.mock('@/hooks/useEmergencyHistory', () => ({
  useEmergencyHistory: () => ({
    events: [],
    loadedCount: 0,
    loading: false,
    error: state.error,
    retry: vi.fn(),
  }),
}))
beforeEach(() => {
  state.error = null
  state.value = null
})
it('un evento inexistente permanece null, sin crear un incidente por defaults', () => {
  function Probe() {
    const event = useEmergencyEvent('missing')
    return <div>{event.event ? 'invented' : 'missing'}</div>
  }
  render(<Probe />)
  expect(screen.getByText('missing')).toBeVisible()
})
it('un error de permisos en el historial se muestra con reintento', () => {
  state.error = 'Tu sesión no tiene permiso para consultar este recurso.'
  render(
    <MemoryRouter>
      <EmergenciesPage />
    </MemoryRouter>,
  )
  expect(screen.getByText(state.error)).toBeVisible()
  expect(screen.getByRole('button', { name: /Reintentar/ })).toBeVisible()
  expect(screen.queryByText('Sin eventos')).not.toBeInTheDocument()
})
