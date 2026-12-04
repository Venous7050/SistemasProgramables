/*
 * PROYECTO: MotoSOS
 * MATERIA: Sistemas Programables
 * INTEGRANTES:
 * Alan Mauricio Martínez Coronado — 23240005
 * Emmanuel Alejandro García Silva — 23240007
 * Cristobal Guerrero Fernandez — 23240014
 * OBJETIVO: Verificar codex funcionales mediante pruebas automatizadas.
 */
import { fireEvent, render, screen, waitFor } from '@testing-library/react'
import { Vibrate } from 'lucide-react'
import { MemoryRouter, Route, Routes } from 'react-router-dom'
import { describe, expect, it, vi } from 'vitest'
import { HardwareControlCard } from '@/components/ui/HardwareControlCard'
import { CameraPage } from '@/features/camera/CameraPage'
import { EmergencyDetailPage } from '@/features/emergencies/EmergencyDetailPage'

vi.mock('@/features/auth/AuthContext', () => ({
  useAuth: () => ({
    user: { uid: 'admin-1' },
    profile: { activo: true, rol: 'admin' },
    claims: { active: true, admin: true },
    can: () => true,
  }),
}))

vi.mock('@/hooks/useOnlineStatus', () => ({ useOnlineStatus: () => true }))

vi.mock('@/hooks/useBackendStatus', () => ({
  useBackendStatus: () => ({
    status: { projections: true },
    loading: false,
    error: null,
  }),
}))

const mockCapturePhoto = vi.fn(async () => ({
  id: 'manual_1800000000000_abcd1234',
  timestamp: 1800000000000,
  fecha_hora_local: '2027-01-15T00:00:00.000Z',
  size: 4096,
  ruta: 'moto_sos/evidencias/manual_1800000000000_abcd1234.jpg',
}))
const mockStartViewing = vi.fn()
const mockStopViewing = vi.fn()

vi.mock('@/hooks/useCameraCapabilities', () => ({
  useCameraCapabilities: () => ({
    state: 'image' as const,
    checkedAt: 1800000000000,
    lastFrameAt: 1800000000000,
    frameSequence: 1,
    frameSamples: [],
    videoFps: 0,
    frameIntervalMs: null,
    analysisImage: null,
    loading: false,
    image: 'blob:live-camera-frame',
    livePreview: true,
    paused: false,
    capturing: false,
    lastCapture: {
      id: 'manual_1800000000000_abcd1234',
      timestamp: 1800000000000,
      fecha_hora_local: '2027-01-15T00:00:00.000Z',
    },
    captureError: null,
    startViewing: mockStartViewing,
    stopViewing: mockStopViewing,
    capturePhoto: mockCapturePhoto,
    retry: vi.fn(),
  }),
}))

vi.mock('@/hooks/useRealtimeResource', () => ({
  useRealtimeResource: () => ({
    value: {
      id: '-P5gJ1o2EVCoG8ThSzWj',
      timestamp: 1800000000000,
      tipo: 'EMERGENCIA_CONFIRMADA',
      estado: 'NOTIFICADO',
      foto_storage: {
        estado: 'GUARDADO',
        origen: 'LOCAL_PRIVADO',
        ruta: 'moto_sos/evidencias/-P5gJ1o2EVCoG8ThSzWj.jpg',
      },
    },
    loading: false,
    error: null,
    status: 'ready' as const,
    retry: vi.fn(),
  }),
}))

vi.mock('@/hooks/useEmergencyEvent', () => ({
  useEmergencyEvent: () => ({
    loading: false,
    error: null,
    supplementErrors: [],
    retry: vi.fn(),
    event: {
      id: '-P5gJ1o2EVCoG8ThSzWj',
      timestamp: 1800000000000,
      fecha_hora_local: '2027-01-15T00:00:00.000Z',
      tipo: 'EMERGENCIA_CONFIRMADA',
      estado: 'NOTIFICADO',
      fuerza_g_reportada: 2.45,
      temperatura: 29.5,
      bpm: 88,
      latitud: 21.1219,
      longitud: -101.6825,
      ubicacion_tipo: 'GPS_ACTUAL',
      foto_local: '-P5gJ1o2EVCoG8ThSzWj.jpg',
      foto_anotada_local: '-P5gJ1o2EVCoG8ThSzWj_analizada.jpg',
      foto_storage: {
        estado: 'GUARDADO',
        origen: 'LOCAL_PRIVADO',
        ruta: 'moto_sos/evidencias/-P5gJ1o2EVCoG8ThSzWj.jpg',
      },
      analisis_ia: {
        estado: 'OK',
        objetos: [{ clase: 'car', descripcion: 'Automóvil', confianza: 0.92 }],
        vehiculos: { Automóvil: 1 },
        entorno: {},
        placas_candidatas: [
          { texto: 'GUA123A', formato: 'AUTO_PARTICULAR_MX', confianza_ocr: 0.84, verificada: false },
        ],
        placas_verificadas: false,
        errores: [],
      },
    },
  }),
}))

vi.mock('@/hooks/useEvidenceObjectUrl', () => ({
  useEvidenceObjectUrl: (eventId: string | undefined, enabled: boolean) => ({
    url: enabled && eventId ? `blob:evidence-${eventId}` : null,
    loading: false,
    error: null,
  }),
}))

vi.mock('@/components/maps/MapPanel', () => ({
  MapPanel: ({ label }: { label: string }) => <div data-testid="map-panel">{label}</div>,
}))

describe('Validaciones funcionales MotoSOS Web (Pruebas B, E y F)', () => {
  it('Prueba B: no muestra el vibrador como encendido cuando Firebase solicitó ON pero el GPIO físico reporta OFF', () => {
    const onChange = vi.fn()
    render(
      <HardwareControlCard
        label="Vibrador"
        description="Alerta háptica"
        icon={Vibrate}
        requested="ON"
        reported={{
          actuador: 'vibrador',
          valor: 'OFF',
          estado: 'EJECUTADO',
          salida_gpio: false,
          confirmacion: 'LECTURA_SALIDA_GPIO',
          actualizado: 1800000000000,
          request_id: 'req-12345678',
        }}
        mqttStage="PUBLICADO_MQTT"
        espConnected={true}
        busy={false}
        disabled={false}
        onChange={onChange}
      />,
    )
    expect(screen.getByText('GPIO confirmado: OFF')).toBeInTheDocument()
    expect(screen.getByText('Estado físico (salida GPIO): OFF')).toBeInTheDocument()
    const toggle = screen.getByRole('switch', { name: 'Vibrador: solicitar ON' })
    expect(toggle).toHaveAttribute('aria-checked', 'false')
  })

  it('Prueba E: sección Cámara IP incluye controles manuales de visualización y captura bajo demanda', async () => {
    render(
      <MemoryRouter>
        <CameraPage />
      </MemoryRouter>,
    )
    expect(screen.getByRole('button', { name: /Iniciar visualización/i })).toBeInTheDocument()
    expect(screen.getByRole('button', { name: /Detener visualización/i })).toBeInTheDocument()
    const captureBtn = screen.getByRole('button', { name: /Capturar fotografía/i })
    expect(captureBtn).toBeInTheDocument()
    expect(screen.getByAltText('Vista en tiempo real de la cámara del casco')).toHaveAttribute(
      'src',
      'blob:live-camera-frame',
    )

    fireEvent.click(captureBtn)
    await waitFor(() => expect(mockCapturePhoto).toHaveBeenCalledTimes(1))
    fireEvent.click(screen.getByRole('button', { name: /Detener visualización/i }))
    expect(mockStopViewing).toHaveBeenCalledTimes(1)
  })

  it('Prueba F: detalle de incidente muestra fotografía privada, estado de almacenamiento, vehículos y placas candidatas', () => {
    render(
      <MemoryRouter initialEntries={['/emergencias/-P5gJ1o2EVCoG8ThSzWj']}>
        <Routes>
          <Route path="/emergencias/:id" element={<EmergencyDetailPage />} />
        </Routes>
      </MemoryRouter>,
    )
    const img = screen.getByAltText('Evidencia del evento')
    expect(img).toHaveAttribute('src', 'blob:evidence--P5gJ1o2EVCoG8ThSzWj_analizada')
    expect(screen.getByText('GUARDADO (Almacenamiento privado local)')).toBeInTheDocument()
    expect(screen.getByText('Automóvil: 1')).toBeInTheDocument()
    expect(screen.getByText('GUA123A')).toBeInTheDocument()

    // Alternar a fotografía original
    fireEvent.click(screen.getByRole('button', { name: /Ver original/i }))
    expect(screen.getByAltText('Evidencia del evento')).toHaveAttribute(
      'src',
      'blob:evidence--P5gJ1o2EVCoG8ThSzWj',
    )
  })
})
