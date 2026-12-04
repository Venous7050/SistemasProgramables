/*
 * PROYECTO: MotoSOS
 * MATERIA: Sistemas Programables
 * INTEGRANTES:
 * Alan Mauricio Martínez Coronado — 23240005
 * Emmanuel Alejandro García Silva — 23240007
 * Cristobal Guerrero Fernandez — 23240014
 * OBJETIVO: Presentar y gestionar el componente de interfaz Login Page.
 */
import { Eye, EyeOff, KeyRound, Mail, ShieldCheck } from 'lucide-react'
import { type FormEvent, useEffect, useState } from 'react'
import { useLocation, useNavigate } from 'react-router-dom'

import { Brand } from '@/components/layout/Brand'
import { ThemeToggle } from '@/components/layout/ThemeToggle'
import { Button } from '@/components/ui/Button'
import { Card } from '@/components/ui/Card'
import { useAuth } from '@/features/auth/AuthContext'
import { errorMessage } from '@/utils/format'

export function LoginPage() {
  const auth = useAuth()
  const navigate = useNavigate()
  const location = useLocation()
  const [email, setEmail] = useState('')
  const [password, setPassword] = useState('')
  const [showPassword, setShowPassword] = useState(false)
  const [resetMode, setResetMode] = useState(false)
  const [message, setMessage] = useState<string | null>(null)
  const [error, setError] = useState<string | null>(null)

  useEffect(() => {
    if (auth.user && auth.profile?.activo) navigate('/dashboard', { replace: true })
  }, [auth.user, auth.profile, navigate])

  async function submit(event: FormEvent) {
    event.preventDefault()
    setError(null)
    setMessage(null)
    try {
      if (resetMode) {
        await auth.resetPassword(email)
        setMessage('Si la cuenta existe, Firebase enviará las instrucciones de recuperación.')
      } else {
        await auth.signIn(email, password)
        const destination = (location.state as { from?: { pathname?: string } } | null)?.from
          ?.pathname
        navigate(destination || '/dashboard', { replace: true })
      }
    } catch (submitError) {
      setError(errorMessage(submitError))
    }
  }

  return (
    <main className="grid min-h-screen lg:grid-cols-[1.05fr_.95fr]">
      <section className="relative hidden overflow-hidden border-r border-[var(--line)] bg-[var(--sidebar)] p-12 lg:flex lg:flex-col lg:justify-between">
        <Brand />
        <div className="relative z-10 max-w-xl">
          <p className="eyebrow mb-4">Casco inteligente · acceso autorizado</p>
          <h1 className="text-6xl font-bold tracking-[-0.06em]">Cada señal cuenta.</h1>
          <p className="muted mt-5 max-w-lg text-lg leading-8">
            Telemetría, ubicación y evidencia del ecosistema Moto-SOS en un panel diseñado para leer
            lo importante sin inventar datos.
          </p>
        </div>
        <div className="muted relative z-10 flex items-center gap-3 text-sm">
          <ShieldCheck className="text-[var(--cyan)]" /> Acceso exclusivo para cuentas autorizadas
        </div>
        <div className="absolute top-1/3 right-[-12rem] h-[34rem] w-[34rem] rounded-full bg-cyan-400/10 blur-3xl" />
      </section>

      <section className="relative flex items-center justify-center px-5 pt-20 pb-5 sm:px-10 sm:pb-10">
        <div className="absolute top-4 right-4">
          <ThemeToggle />
        </div>
        <Card className="w-full max-w-md p-6 sm:p-8">
          <div className="mb-8 lg:hidden">
            <Brand />
          </div>
          <p className="eyebrow mb-2">{resetMode ? 'Recuperar acceso' : 'Bienvenido'}</p>
          <h2 className="text-3xl font-bold tracking-[-0.04em]">
            {resetMode ? 'Restablece tu contraseña' : 'Inicia sesión'}
          </h2>
          <p className="muted mt-2 text-sm leading-6">
            {resetMode
              ? 'Usa el correo registrado por el administrador.'
              : 'No existe registro público. Solo pueden entrar cuentas autorizadas.'}
          </p>

          <form className="mt-7 grid gap-5" onSubmit={submit}>
            <div className="field">
              <label htmlFor="email">Correo electrónico</label>
              <div className="relative">
                <Mail className="absolute top-3.5 left-3 text-[var(--muted)]" size={18} />
                <input
                  id="email"
                  className="input !pl-10"
                  type="email"
                  autoComplete="email"
                  required
                  value={email}
                  onChange={(event) => setEmail(event.target.value)}
                />
              </div>
            </div>
            {!resetMode && (
              <div className="field">
                <label htmlFor="password">Contraseña</label>
                <div className="relative">
                  <KeyRound className="absolute top-3.5 left-3 text-[var(--muted)]" size={18} />
                  <input
                    id="password"
                    className="input !px-10"
                    type={showPassword ? 'text' : 'password'}
                    autoComplete="current-password"
                    required
                    value={password}
                    onChange={(event) => setPassword(event.target.value)}
                  />
                  <button
                    type="button"
                    className="absolute top-3 right-3 p-1 text-[var(--muted)]"
                    onClick={() => setShowPassword((value) => !value)}
                    aria-label={showPassword ? 'Ocultar contraseña' : 'Mostrar contraseña'}
                  >
                    {showPassword ? <EyeOff size={18} /> : <Eye size={18} />}
                  </button>
                </div>
              </div>
            )}

            {error && (
              <div
                className="rounded-xl border border-red-400/30 bg-red-400/10 p-3 text-sm text-[var(--red)]"
                role="alert"
              >
                {error}
              </div>
            )}
            {message && (
              <div
                className="rounded-xl border border-emerald-400/30 bg-emerald-400/10 p-3 text-sm text-[var(--green)]"
                role="status"
              >
                {message}
              </div>
            )}

            <Button type="submit" disabled={auth.loading}>
              {auth.loading
                ? 'Verificando…'
                : resetMode
                  ? 'Enviar instrucciones'
                  : 'Entrar al panel'}
            </Button>
          </form>
          <button
            type="button"
            className="muted mt-5 w-full text-center text-sm underline decoration-transparent underline-offset-4 hover:text-[var(--text)] hover:decoration-current"
            onClick={() => {
              setResetMode((value) => !value)
              setError(null)
              setMessage(null)
            }}
          >
            {resetMode ? 'Volver al inicio de sesión' : '¿Olvidaste tu contraseña?'}
          </button>
        </Card>
      </section>
    </main>
  )
}
