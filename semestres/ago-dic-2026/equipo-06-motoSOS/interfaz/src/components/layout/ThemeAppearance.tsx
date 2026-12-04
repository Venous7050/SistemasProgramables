/*
 * PROYECTO: MotoSOS
 * MATERIA: Sistemas Programables
 * INTEGRANTES:
 * Alan Mauricio Martínez Coronado — 23240005
 * Emmanuel Alejandro García Silva — 23240007
 * Cristobal Guerrero Fernandez — 23240014
 * OBJETIVO: Presentar y gestionar el componente de interfaz Theme Appearance.
 */
import { useEffect } from 'react'
import { useTheme } from '@/hooks/useTheme'

/** Keeps the saved appearance active on public, loading and protected screens. */
export function ThemeAppearance() {
  const { theme } = useTheme()
  useEffect(() => {
    const light = theme === 'light'
    document.documentElement.classList.toggle('light', light)
    document.documentElement.dataset.theme = theme
    document
      .querySelector('meta[name="theme-color"]')
      ?.setAttribute('content', light ? '#f8fafc' : '#0b1117')
  }, [theme])
  return null
}
