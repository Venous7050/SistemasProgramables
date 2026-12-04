
/*
 * PROYECTO: MotoSOS
 * MATERIA: Sistemas Programables
 * INTEGRANTES:
 * Alan Mauricio Martínez Coronado — 23240005
 * Emmanuel Alejandro García Silva — 23240007
 * Cristobal Guerrero Fernandez — 23240014
 * OBJETIVO: Verificar history live pagination mediante pruebas automatizadas.
 */
import { act, renderHook, waitFor } from '@testing-library/react'
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'
import { useEmergencyHistory } from '@/hooks/useEmergencyHistory'

type Row = { key: string; value: Record<string, unknown> }
type Target = {
  path: string
  constraints?: { limit?: number; before?: { timestamp: number; key: string } }[]
}

const fixture = vi.hoisted(() => ({
  data: {} as Record<string, Record<string, unknown>>,
  listeners: new Set<{ target: Target; emit: () => void }>(),
  admin: false,
  ready: true,
}))

vi.mock('@/features/auth/AuthContext', () => ({
  useAuth: () => ({
    user: { uid: 'qa' },
    claims: { active: true, admin: fixture.admin },
    can: () => true,
  }),
}))

vi.mock('@/hooks/useOnlineStatus', () => ({
  useOnlineStatus: () => true,
}))

vi.mock('@/services/firebase/config', () => ({
  isFirebaseConfigured: true,
  getFirebaseServices: () => ({ database: {} }),
}))

vi.mock('firebase/database', () => ({
  ref: (_: unknown, path: string) => ({ path }),

  query: (target: Target, ...constraints: NonNullable<Target['constraints']>) => ({
    ...target,
    constraints,
  }),

  orderByChild: () => ({}),

  limitToLast: (limit: number) => ({ limit }),

  endBefore: (timestamp: number, key: string) => ({
    before: { timestamp, key },
  }),

  onValue: (target: Target, consume: (snapshot: unknown) => void) => {
    const listener = {
      target,

      emit: () => {
        if (!fixture.listeners.has(listener)) return

        if (target.path === 'moto_sos/vistas/meta') {
          consume({
            child: (key: string) => ({
              val: () => (key === 'completa' ? fixture.ready : fixture.data.meta),
            }),
          })
          return
        }

        let rows: Row[] = Object.entries(
          fixture.data[target.path] ?? {},
        ).map(([key, value]) => ({
          key,
          value: value as Row['value'],
        }))

        rows.sort(
          (a, b) =>
            Number(a.value.timestamp) - Number(b.value.timestamp) ||
            (a.key < b.key ? -1 : a.key > b.key ? 1 : 0),
        )

        const before = target.constraints?.find((c) => c.before)?.before

        if (before)
          rows = rows.filter(
            (r) =>
              Number(r.value.timestamp) < before.timestamp ||
              (r.value.timestamp === before.timestamp && r.key < before.key),
          )

        const limit = target.constraints?.find((c) => c.limit)?.limit

        if (limit) rows = rows.slice(-limit)

        consume({
          exists: () => rows.length > 0,

          val: () => Object.fromEntries(
            rows.map((r) => [r.key, r.value]),
          ),

          forEach: (visit: (child: unknown) => void) =>
            rows.forEach((r) =>
              visit({ key: r.key, val: () => r.value }),
            ),
        })
      },
    }

    fixture.listeners.add(listener)
    queueMicrotask(listener.emit)

    return () => {
      fixture.listeners.delete(listener)
    }
  },
}))

const emit = async () => {
  await act(async () => {
    for (const listener of [...fixture.listeners]) listener.emit()
  })
}

const event = (timestamp: number, tipo = 'EMERGENCIA_CONFIRMADA') => ({
  timestamp,
  tipo,
  estado: 'NOTIFICADO',
})

beforeEach(() => {
  fixture.listeners.clear()
  fixture.ready = true
  fixture.admin = false

  fixture.data = {
    meta: {},
    'moto_sos/vistas/emergencias': Object.fromEntries(
      ['a', 'b', 'c', 'd', 'e', 'f'].map((key, i) => [key, event(i + 1)]),
    ),
  }
})

afterEach(() => {
  fixture.listeners.clear()
  vi.unstubAllEnvs()
})

describe('historial operativo en tiempo real', () => {
  it('respeta el orden de claves Firebase con mayúsculas y guion bajo en empates', async () => {
    fixture.data['moto_sos/vistas/emergencias'] = Object.fromEntries(
      ['A', 'Z', '_', 'a'].map((key) => [key, event(10)]),
    )

    const { result } = renderHook(() => useEmergencyHistory(2))

    await waitFor(() =>
      expect(result.current.events.map((e) => e.id)).toEqual(['a', '_']),
    )

    act(() => result.current.loadMore())

    await waitFor(() =>
      expect(result.current.events.map((e) => e.id)).toEqual([
        'a', '_', 'Z', 'A',
      ]),
    )
  })

  it('recibe nuevos eventos después de paginar, sin huecos, duplicados ni listeners supervivientes', async () => {
    const { result, unmount } = renderHook(() => useEmergencyHistory(2))

    await waitFor(() =>
      expect(result.current.events.map((e) => e.id)).toEqual(['f', 'e']),
    )

    act(() => result.current.loadMore())

    await waitFor(() =>
      expect(result.current.events.map((e) => e.id)).toEqual([
        'f', 'e', 'd', 'c',
      ]),
    )

    fixture.data['moto_sos/vistas/emergencias'].g = event(7)

    await emit()

    await waitFor(() =>
      expect(result.current.events.map((e) => e.id)).toEqual([
        'g', 'f', 'e', 'd',
      ]),
    )

    act(() => result.current.loadMore())

    await waitFor(() =>
      expect(result.current.events.map((e) => e.id)).toEqual([
        'g', 'f', 'e', 'd', 'c', 'b',
      ]),
    )

    delete fixture.data['moto_sos/vistas/emergencias'].f

    await emit()

    await waitFor(() =>
      expect(result.current.events.map((e) => e.id)).toEqual([
        'g', 'e', 'd', 'c', 'b', 'a',
      ]),
    )

    expect(result.current.mayHaveMore).toBe(false)

    unmount()

    expect(fixture.listeners.size).toBe(0)
  })

  it('retira y restaura registros de páginas ya cargadas al cambiar el registro de archivado', async () => {
    const { result } = renderHook(() => useEmergencyHistory(2))

    await waitFor(() =>
      expect(result.current.events).toHaveLength(2),
    )

    act(() => result.current.loadMore())

    await waitFor(() =>
      expect(result.current.events).toHaveLength(4),
    )

    fixture.data.meta = {
      archivados: {
        f: { estado: 'ARCHIVADO' },
        c: { estado: 'ARCHIVADO' },
      },
    }

    await emit()

    await waitFor(() =>
      expect(result.current.events.map((e) => e.id)).toEqual(['e', 'd']),
    )

    fixture.data.meta = {
      archivados: {
        f: { estado: 'RESTAURADO' },
      },
    }

    await emit()

    await waitFor(() =>
      expect(result.current.events.map((e) => e.id)).toEqual([
        'f', 'e', 'd', 'c',
      ]),
    )
  })

  it('atraviesa páginas archivadas y conserva registros nuevos aun con timestamp anterior al inicio', async () => {
    fixture.data.meta = {
      inicio_real: 9999,
      archivados: Object.fromEntries(
        ['a', 'b', 'c', 'd', 'e', 'f'].map((id) => [
          id,
          { estado: 'ARCHIVADO' },
        ]),
      ),
    }

    const { result } = renderHook(() => useEmergencyHistory(2))

    await waitFor(() => {
      expect(result.current.loading).toBe(false)
      expect(result.current.mayHaveMore).toBe(false)
    })

    expect(result.current.events).toEqual([])

    fixture.data['moto_sos/vistas/emergencias'].new = event(8, 'SIMULACRO')

    await emit()

    await waitFor(() =>
      expect(result.current.events.map((e) => [e.id, e.tipo])).toEqual([
        ['new', 'SIMULACRO'],
      ]),
    )
  })

  it('resuelve empates de timestamp por ID y aplica el archivado también en fallback legado', async () => {
    // Habilitar el modo de compatibilidad únicamente para esta prueba.
    // GitHub Actions utiliza el modo projections de forma predeterminada.
    vi.stubEnv('VITE_DATA_MODE', 'auto')

    fixture.admin = true
    fixture.ready = false

    fixture.data['moto_sos/historico_accidentes'] = Object.fromEntries(
      ['a', 'b', 'c', 'd'].map((key) => [key, event(10)]),
    )

    fixture.data.meta = {
      archivados: {
        d: { estado: 'ARCHIVADO' },
      },
    }

    const { result } = renderHook(() => useEmergencyHistory(2))

    await waitFor(() =>
      expect(result.current.events.map((e) => e.id)).toEqual(['c']),
    )

    act(() => result.current.loadMore())

    await waitFor(() =>
      expect(result.current.events.map((e) => e.id)).toEqual(['c', 'b', 'a']),
    )
  })
})

