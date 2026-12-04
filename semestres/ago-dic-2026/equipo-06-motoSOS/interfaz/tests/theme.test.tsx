/*
 * PROYECTO: MotoSOS
 * MATERIA: Sistemas Programables
 * INTEGRANTES:
 * Alan Mauricio Martínez Coronado — 23240005
 * Emmanuel Alejandro García Silva — 23240007
 * Cristobal Guerrero Fernandez — 23240014
 * OBJETIVO: Verificar theme mediante pruebas automatizadas.
 */
import { fireEvent, render, screen } from '@testing-library/react'
import { afterEach, describe, expect, it } from 'vitest'

import { ThemeAppearance } from '@/components/layout/ThemeAppearance'
import { ThemeToggle } from '@/components/layout/ThemeToggle'

afterEach(() => {
  localStorage.removeItem('motosos-theme')
  document.documentElement.classList.remove('light')
  delete document.documentElement.dataset.theme
})

describe('tema compartido entre pantallas y controles', () => {
  it('sincroniza los interruptores y restaura la preferencia al volver a montar la aplicación', () => {
    const view = render(
      <>
        <ThemeAppearance />
        <ThemeToggle />
        <ThemeToggle />
      </>,
    )
    expect(document.documentElement.dataset.theme).toBe('dark')
    fireEvent.click(screen.getAllByRole('button', { name: 'Activar modo claro' })[0])
    expect(document.documentElement).toHaveClass('light')
    expect(screen.getAllByRole('button', { name: 'Activar modo oscuro' })).toHaveLength(2)
    view.unmount()
    render(
      <>
        <ThemeAppearance />
        <ThemeToggle />
      </>,
    )
    expect(document.documentElement.dataset.theme).toBe('light')
    expect(screen.getByRole('button', { name: 'Activar modo oscuro' })).toBeInTheDocument()
    fireEvent.click(screen.getByRole('button', { name: 'Activar modo oscuro' }))
    expect(document.documentElement).not.toHaveClass('light')
  })
})
