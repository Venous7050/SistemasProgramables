/*
 * PROYECTO: MotoSOS
 * MATERIA: Sistemas Programables
 * INTEGRANTES:
 * Alan Mauricio Martínez Coronado — 23240005
 * Emmanuel Alejandro García Silva — 23240007
 * Cristobal Guerrero Fernandez — 23240014
 * OBJETIVO: Presentar y gestionar el componente de interfaz Auth Context.
 */
import {
  createContext,
  type PropsWithChildren,
  useCallback,
  useContext,
  useEffect,
  useMemo,
  useRef,
  useState,
} from 'react'
import {
  onIdTokenChanged,
  sendPasswordResetEmail,
  signInWithEmailAndPassword,
  signOut as firebaseSignOut,
  type User,
} from 'firebase/auth'
import { onValue, ref } from 'firebase/database'
import { getFirebaseServices, isFirebaseConfigured } from '@/services/firebase/config'
import { type UserProfile, userProfileSchema } from '@/types/domain'
import { useOnlineStatus } from '@/hooks/useOnlineStatus'
import { errorMessage } from '@/utils/format'

type Claims = { admin: boolean; reader: boolean; active: boolean; sessionVersion: number }
type AuthContextValue = {
  user: User | null
  profile: UserProfile | null
  claims: Claims
  loading: boolean
  error: string | null
  signIn: (email: string, password: string) => Promise<void>
  signOut: () => Promise<void>
  resetPassword: (email: string) => Promise<void>
  refreshSession: () => Promise<void>
  can: (permission: keyof UserProfile['permisos']) => boolean
}
const AuthContext = createContext<AuthContextValue | null>(null)
const defaultClaims: Claims = { admin: false, reader: false, active: false, sessionVersion: 0 }
export function sessionValid(profile: UserProfile | null, claims: Claims) {
  return (
    profile?.activo === true &&
    profile.acceso_bloqueado !== true &&
    claims.active === true &&
    (profile.version_sesion ?? 0) === claims.sessionVersion
  )
}
async function clearPrivateCaches() {
  if ('caches' in window) {
    const keys = await caches.keys()
    await Promise.all(
      keys.filter((key) => key.startsWith('motosos-')).map((key) => caches.delete(key)),
    )
  }
  sessionStorage.clear()
}
export function AuthProvider({ children }: PropsWithChildren) {
  const [user, setUser] = useState<User | null>(null),
    [profile, setProfile] = useState<UserProfile | null>(null)
  const [rawClaims, setRawClaims] = useState(defaultClaims),
    [loading, setLoading] = useState(true),
    [error, setError] = useState<string | null>(null)
  const [attempt, setAttempt] = useState(0)
  const generation = useRef(0)
  const online = useOnlineStatus()
  useEffect(() => {
    if (!isFirebaseConfigured) {
      setLoading(false)
      return
    }
    const { auth, database } = getFirebaseServices()
    let disposed = false,
      stopProfile: (() => void) | undefined,
      timer: ReturnType<typeof setTimeout> | undefined
    const stop = onIdTokenChanged(auth, async (next) => {
      const current = ++generation.current
      stopProfile?.()
      stopProfile = undefined
      clearTimeout(timer)
      setUser(next)
      setProfile(null)
      setRawClaims(defaultClaims)
      setError(null)
      setLoading(Boolean(next))
      if (!next) return
      const valid = () =>
        !disposed && generation.current === current && auth.currentUser?.uid === next.uid
      if (!navigator.onLine) {
        setError('Sin conexión. No podemos validar el perfil ni los permisos guardados.')
        setLoading(false)
        return
      }
      timer = setTimeout(() => {
        if (valid()) {
          setError(
            'No se pudo verificar el perfil a tiempo. Revisa la conexión y vuelve a intentarlo.',
          )
          setLoading(false)
        }
      }, 8000)
      try {
        const result = await next.getIdTokenResult()
        if (!valid()) return
        setRawClaims({
          admin: result.claims.motosos_admin === true,
          reader: result.claims.motosos_reader === true || result.claims.motosos_admin === true,
          active: result.claims.motosos_active === true,
          sessionVersion:
            typeof result.claims.motosos_session_version === 'number'
              ? result.claims.motosos_session_version
              : 0,
        })
        stopProfile = onValue(
          ref(database, `moto_sos/usuarios/${next.uid}`),
          (snapshot) => {
            if (!valid()) return
            clearTimeout(timer)
            const parsed = snapshot.exists()
              ? userProfileSchema.safeParse({ uid: next.uid, ...snapshot.val() })
              : null
            setProfile(parsed?.success ? parsed.data : null)
            setError(
              parsed?.success
                ? null
                : 'Tu perfil no está disponible. Solicita al administrador que revise tu acceso.',
            )
            setLoading(false)
          },
          (failure) => {
            if (valid()) {
              clearTimeout(timer)
              setError(errorMessage(failure))
              setLoading(false)
            }
          },
        )
      } catch (failure) {
        if (valid()) {
          clearTimeout(timer)
          setError(errorMessage(failure))
          setLoading(false)
        }
      }
    })
    return () => {
      disposed = true
      clearTimeout(timer)
      stopProfile?.()
      stop()
    }
  }, [attempt, online])
  const signIn = useCallback(async (email: string, password: string) => {
    setLoading(true)
    setError(null)
    try {
      await signInWithEmailAndPassword(getFirebaseServices().auth, email.trim(), password)
    } catch (failure) {
      setLoading(false)
      throw failure
    }
  }, [])
  const signOut = useCallback(async () => {
    if (isFirebaseConfigured) await firebaseSignOut(getFirebaseServices().auth)
    await clearPrivateCaches()
  }, [])
  const resetPassword = useCallback(async (email: string) => {
    await sendPasswordResetEmail(getFirebaseServices().auth, email.trim())
  }, [])
  const refreshSession = useCallback(async () => {
    if (!navigator.onLine) {
      setError('Sin conexión. Conéctate para verificar la sesión.')
      return
    }
    try {
      await getFirebaseServices().auth.currentUser?.getIdToken(true)
      setAttempt((value) => value + 1)
    } catch (failure) {
      setError(errorMessage(failure))
      setLoading(false)
    }
  }, [])
  const valid = sessionValid(profile, rawClaims)
  const claims = useMemo(
    () => ({
      ...rawClaims,
      active: valid,
      reader: valid && rawClaims.reader,
      admin: valid && rawClaims.admin && profile?.rol === 'admin',
    }),
    [rawClaims, valid, profile?.rol],
  )
  const can = useCallback(
    (permission: keyof UserProfile['permisos']) =>
      valid && (claims.admin || profile?.permisos[permission] === true),
    [valid, claims.admin, profile],
  )
  const value = useMemo(
    () => ({
      user,
      profile,
      claims,
      loading,
      error,
      signIn,
      signOut,
      resetPassword,
      refreshSession,
      can,
    }),
    [user, profile, claims, loading, error, signIn, signOut, resetPassword, refreshSession, can],
  )
  return <AuthContext.Provider value={value}>{children}</AuthContext.Provider>
}
export function useAuth() {
  const context = useContext(AuthContext)
  if (!context) throw new Error('useAuth debe utilizarse dentro de AuthProvider')
  return context
}
