/*
 * PROYECTO: MotoSOS
 * MATERIA: Sistemas Programables
 * INTEGRANTES:
 * Alan Mauricio Martínez Coronado — 23240005
 * Emmanuel Alejandro García Silva — 23240007
 * Cristobal Guerrero Fernandez — 23240014
 * OBJETIVO: Implementar la integración de datos pwa de la interfaz.
 */
import { registerSW } from 'virtual:pwa-register'
type UpdateState = { pending: boolean; postponed: boolean; applying: boolean; error: string | null }
let state: UpdateState = { pending: false, postponed: false, applying: false, error: null }
const listeners = new Set<() => void>()
let applyUpdate: ((reload?: boolean) => Promise<void>) | undefined
function change(patch: Partial<UpdateState>) {
  state = { ...state, ...patch }
  listeners.forEach((listener) => listener())
}
export const pwaUpdate = {
  subscribe(listener: () => void) {
    listeners.add(listener)
    return () => {
      listeners.delete(listener)
    }
  },
  snapshot: () => state,
  postpone: () => change({ postponed: true }),
  async apply() {
    if (!applyUpdate || state.applying) return
    change({ applying: true, error: null })
    try {
      await applyUpdate(true)
    } catch {
      change({
        applying: false,
        error: 'No se pudo aplicar la actualización. Conéctate y vuelve a intentarlo.',
      })
    }
  },
}
export function startPwa() {
  applyUpdate = registerSW({
    immediate: true,
    onNeedRefresh() {
      change({ pending: true, postponed: false })
      window.dispatchEvent(new CustomEvent('motosos:pwa-update'))
    },
  })
}
