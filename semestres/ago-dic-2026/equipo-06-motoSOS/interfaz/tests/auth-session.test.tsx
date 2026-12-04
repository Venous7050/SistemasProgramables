/*
 * PROYECTO: MotoSOS
 * MATERIA: Sistemas Programables
 * INTEGRANTES:
 * Alan Mauricio Martínez Coronado — 23240005
 * Emmanuel Alejandro García Silva — 23240007
 * Cristobal Guerrero Fernandez — 23240014
 * OBJETIVO: Verificar auth session mediante pruebas automatizadas.
 */
import { act, render, screen, waitFor } from '@testing-library/react'
import { beforeEach, describe, expect, it, vi } from 'vitest'
import { AuthProvider, useAuth } from '@/features/auth/AuthContext'
import { deniedPermissions } from '@/config/permissions'
const mock = vi.hoisted(() => ({
  auth: { currentUser: null as any },
  token: undefined as any,
  profiles: new Map<string, any>(),
  installed: [] as string[],
}))
vi.mock('@/services/firebase/config', () => ({
  isFirebaseConfigured: true,
  getFirebaseServices: () => ({ auth: mock.auth, database: {} }),
}))
vi.mock('@/hooks/useOnlineStatus', () => ({ useOnlineStatus: () => true }))
vi.mock('firebase/auth', () => ({
  onIdTokenChanged: (_auth: any, callback: any) => {
    mock.token = callback
    return () => {}
  },
  sendPasswordResetEmail: vi.fn(),
  signInWithEmailAndPassword: vi.fn(),
  signOut: vi.fn(),
}))
vi.mock('firebase/database', () => ({
  ref: (_db: any, path: string) => path,
  onValue: (path: string, callback: any) => {
    mock.installed.push(path)
    mock.profiles.set(path, callback)
    return () => mock.profiles.delete(path)
  },
}))
function Probe() {
  const auth = useAuth()
  return (
    <div>
      {auth.loading ? 'loading' : auth.claims.active ? 'active' : 'denied'}:{auth.user?.uid}:
      {auth.claims.admin ? 'admin' : 'reader'}
    </div>
  )
}
async function token(uid: string, claims: object = { motosos_active: true, motosos_reader: true }) {
  const user = { uid, getIdTokenResult: async () => ({ claims }) }
  mock.auth.currentUser = user
  await act(() => mock.token(user))
}
function profile(uid: string, data: object) {
  act(() =>
    mock.profiles.get(`moto_sos/usuarios/${uid}`)?.({ exists: () => true, val: () => data }),
  )
}
beforeEach(() => {
  mock.auth.currentUser = null
  mock.installed = []
  mock.profiles.clear()
})
describe('sesiones y listeners', () => {
  it('el administrador vigente hereda los seis permisos aunque no estén repetidos en su perfil', async () => {
    function Privileges() {
      const auth = useAuth()
      const count = Object.keys(deniedPermissions).filter((permission) =>
        auth.can(permission as keyof typeof deniedPermissions),
      ).length
      return (
        <div>
          {auth.claims.admin ? 'admin' : 'reader'}:{count}
        </div>
      )
    }
    render(
      <AuthProvider>
        <Privileges />
      </AuthProvider>,
    )
    await token('owner', { motosos_admin: true, motosos_active: true })
    profile('owner', { activo: true, rol: 'admin' })
    expect(screen.getByText('admin:6')).toBeVisible()
    profile('owner', { activo: false, rol: 'admin' })
    expect(screen.getByText('reader:0')).toBeVisible()
  })
  it('no instala la lectura de un usuario cuyo token terminó después de cambiar de cuenta', async () => {
    let finish: any
    render(
      <AuthProvider>
        <Probe />
      </AuthProvider>,
    )
    const old = {
      uid: 'old',
      getIdTokenResult: () =>
        new Promise((resolve) => {
          finish = resolve
        }),
    }
    mock.auth.currentUser = old
    let pending: Promise<void>
    act(() => {
      pending = mock.token(old)
    })
    await token('new')
    profile('new', { activo: true, rol: 'usuario', permisos: { ver_telemetria: true } })
    await act(async () => {
      finish({ claims: { motosos_active: true, motosos_admin: true } })
      await pending
    })
    expect(mock.installed).toEqual(['moto_sos/usuarios/new'])
    expect(screen.getByText('active:new:reader')).toBeVisible()
  })
  it('no acepta un claim activo ausente y revoca una sesión ante cambios de perfil', async () => {
    render(
      <AuthProvider>
        <Probe />
      </AuthProvider>,
    )
    await token('one', { motosos_reader: true })
    profile('one', { activo: true, rol: 'usuario' })
    expect(screen.getByText('denied:one:reader')).toBeVisible()
    await token('one')
    profile('one', { activo: true, rol: 'usuario' })
    await waitFor(() => expect(screen.getByText('active:one:reader')).toBeVisible())
    profile('one', { activo: false, rol: 'usuario' })
    expect(screen.getByText('denied:one:reader')).toBeVisible()
  })
})
