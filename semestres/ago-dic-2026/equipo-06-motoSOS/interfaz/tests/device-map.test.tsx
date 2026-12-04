/*
 * PROYECTO: MotoSOS
 * MATERIA: Sistemas Programables
 * INTEGRANTES:
 * Alan Mauricio Martínez Coronado — 23240005
 * Emmanuel Alejandro García Silva — 23240007
 * Cristobal Guerrero Fernandez — 23240014
 * OBJETIVO: Verificar device map mediante pruebas automatizadas.
 */
import type { ReactNode } from 'react'
import { render, screen } from '@testing-library/react'
import { describe, expect, it, vi } from 'vitest'
import DeviceMap from '@/components/maps/DeviceMap'
import { MapPanel } from '@/components/maps/MapPanel'

const { setView } = vi.hoisted(() => ({ setView: vi.fn() }))
vi.mock('react-leaflet', () => ({
  MapContainer: ({ children }: { children: ReactNode }) => <div>{children}</div>,
  Marker: ({ position, children }: { position: number[]; children: ReactNode }) => (
    <div data-testid="marker" data-position={position.join(',')}>
      {children}
    </div>
  ),
  Popup: ({ children }: { children: ReactNode }) => <div>{children}</div>,
  TileLayer: () => null,
  useMap: () => ({ setView, getZoom: () => 15 }),
}))

describe('mapa con coordenadas sinteticas aisladas', () => {
  it('actualiza el marcador y recentra al recibir nuevas coordenadas sin recargar', () => {
    const { rerender } = render(<DeviceMap lat={21} lng={-101} label="Prueba actual" />)
    expect(screen.getByTestId('marker')).toHaveAttribute('data-position', '21,-101')
    rerender(<DeviceMap lat={21.01} lng={-101.02} label="Última posición conocida" />)
    expect(screen.getByTestId('marker')).toHaveAttribute('data-position', '21.01,-101.02')
    expect(screen.getByText('Última posición conocida')).toBeInTheDocument()
    expect(setView).toHaveBeenLastCalledWith([21.01, -101.02], 15, { animate: true })
  })
  it('no crea un marcador predeterminado cuando no hay fix ni historial', () => {
    render(<MapPanel position={null} label="Sin fix" />)
    expect(screen.queryByTestId('marker')).not.toBeInTheDocument()
    expect(screen.getByText('Sin posición disponible')).toBeInTheDocument()
  })
})
