/*
 * PROYECTO: MotoSOS
 * MATERIA: Sistemas Programables
 * INTEGRANTES:
 * Alan Mauricio Martínez Coronado — 23240005
 * Emmanuel Alejandro García Silva — 23240007
 * Cristobal Guerrero Fernandez — 23240014
 * OBJETIVO: Verificar ai origins mediante pruebas automatizadas.
 */
import { render, screen } from '@testing-library/react'
import { MemoryRouter } from 'react-router-dom'
import { describe, expect, it, vi } from 'vitest'
import { ArtificialIntelligencePage } from '@/features/ai/ArtificialIntelligencePage'

vi.mock('@/features/auth/AuthContext', () => ({ useAuth: () => ({ can: () => false }) }))
vi.mock('@/hooks/useEmergencyHistory', () => ({
  useEmergencyHistory: () => ({
    loading: false,
    error: null,
    mayHaveMore: false,
    events: ['SIMULACRO', 'CAPTURA_MANUAL', 'EMERGENCIA_CONFIRMADA', 'DESCONOCIDO'].map(
      (tipo, i) => ({
        id: String(i),
        timestamp: 1000 + i,
        tipo,
        analisis_ia: { estado: 'OK', objetos: [], vehiculos: {}, placas_candidatas: [] },
      }),
    ),
  }),
}))
describe('origen de resultados de IA', () => {
  it('distingue simulacros, capturas y emergencias; no inventa el origen faltante', () => {
    render(
      <MemoryRouter>
        <ArtificialIntelligencePage />
      </MemoryRouter>,
    )
    for (const name of [
      'Simulacro analizado',
      'Captura manual analizada',
      'Incidente real analizado',
      'Análisis de origen por confirmar',
    ])
      expect(screen.getByRole('heading', { name })).toBeInTheDocument()
    expect(screen.getAllByRole('heading', { name: 'Incidente real analizado' })).toHaveLength(1)
  })
})
