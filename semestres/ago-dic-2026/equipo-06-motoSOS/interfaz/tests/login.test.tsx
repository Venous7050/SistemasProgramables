/*
 * PROYECTO: MotoSOS
 * MATERIA: Sistemas Programables
 * INTEGRANTES:
 * Alan Mauricio Martínez Coronado — 23240005
 * Emmanuel Alejandro García Silva — 23240007
 * Cristobal Guerrero Fernandez — 23240014
 * OBJETIVO: Verificar login mediante pruebas automatizadas.
 */
import { render, screen } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { MemoryRouter } from 'react-router-dom'
import { describe, expect, it, vi } from 'vitest'

const mocks = vi.hoisted(() => ({
  signIn: vi.fn().mockResolvedValue(undefined),
  resetPassword: vi.fn().mockResolvedValue(undefined),
}))

vi.mock('@/features/auth/AuthContext', () => ({
  useAuth: () => ({
    user: null,
    profile: null,
    loading: false,
    signIn: mocks.signIn,
    resetPassword: mocks.resetPassword,
  }),
}))

import { LoginPage } from '@/features/auth/LoginPage'

describe('inicio de sesión', () => {
  it('no ofrece registro público y envía credenciales a Firebase Auth', async () => {
    const user = userEvent.setup()
    render(
      <MemoryRouter>
        <LoginPage />
      </MemoryRouter>,
    )
    expect(screen.getByText(/No existe registro público/i)).toBeInTheDocument()
    expect(screen.queryByText(/Crear cuenta/i)).not.toBeInTheDocument()
    await user.type(screen.getByLabelText('Correo electrónico'), 'persona@example.com')
    await user.type(screen.getByLabelText('Contraseña'), 'una-clave-segura')
    await user.click(screen.getByRole('button', { name: 'Entrar al panel' }))
    expect(mocks.signIn).toHaveBeenCalledWith('persona@example.com', 'una-clave-segura')
  })

  it('ofrece recuperación de contraseña', async () => {
    const user = userEvent.setup()
    render(
      <MemoryRouter>
        <LoginPage />
      </MemoryRouter>,
    )
    await user.click(screen.getByRole('button', { name: '¿Olvidaste tu contraseña?' }))
    await user.type(screen.getByLabelText('Correo electrónico'), 'persona@example.com')
    await user.click(screen.getByRole('button', { name: 'Enviar instrucciones' }))
    expect(mocks.resetPassword).toHaveBeenCalledWith('persona@example.com')
  })
})
