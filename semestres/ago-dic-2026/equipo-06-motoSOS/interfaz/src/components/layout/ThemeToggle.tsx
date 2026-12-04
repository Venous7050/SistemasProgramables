/*
 * PROYECTO: MotoSOS
 * MATERIA: Sistemas Programables
 * INTEGRANTES:
 * Alan Mauricio Martínez Coronado — 23240005
 * Emmanuel Alejandro García Silva — 23240007
 * Cristobal Guerrero Fernandez — 23240014
 * OBJETIVO: Presentar y gestionar el componente de interfaz Theme Toggle.
 */
import { Moon, Sun } from 'lucide-react'
import { useTheme } from '@/hooks/useTheme'

export function ThemeToggle() {
  const { theme, toggleTheme } = useTheme()
  const light = theme === 'light'

  return (
    <button
      className="button button-secondary !min-h-10 !w-10 !p-0"
      type="button"
      onClick={toggleTheme}
      aria-label={light ? 'Activar modo oscuro' : 'Activar modo claro'}
    >
      {light ? <Moon size={18} /> : <Sun size={18} />}
    </button>
  )
}
