/*
 * PROYECTO: MotoSOS
 * MATERIA: Sistemas Programables
 * INTEGRANTES:
 * Alan Mauricio Martínez Coronado — 23240005
 * Emmanuel Alejandro García Silva — 23240007
 * Cristobal Guerrero Fernandez — 23240014
 * OBJETIVO: Consultar y sincronizar el estado de use Theme en React.
 */
import { useSyncExternalStore } from 'react'

const event = 'motosos-theme-change'
function currentTheme() {
  return localStorage.getItem('motosos-theme') === 'light' ? 'light' : 'dark'
}
function subscribe(listener: () => void) {
  window.addEventListener(event, listener)
  window.addEventListener('storage', listener)
  return () => {
    window.removeEventListener(event, listener)
    window.removeEventListener('storage', listener)
  }
}
export function useTheme() {
  const theme = useSyncExternalStore(subscribe, currentTheme, () => 'dark')
  return {
    theme,
    toggleTheme() {
      localStorage.setItem('motosos-theme', theme === 'dark' ? 'light' : 'dark')
      window.dispatchEvent(new Event(event))
    },
  }
}
