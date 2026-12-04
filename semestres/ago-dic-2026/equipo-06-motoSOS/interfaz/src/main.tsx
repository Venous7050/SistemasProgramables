/*
 * PROYECTO: MotoSOS
 * MATERIA: Sistemas Programables
 * INTEGRANTES:
 * Alan Mauricio Martínez Coronado — 23240005
 * Emmanuel Alejandro García Silva — 23240007
 * Cristobal Guerrero Fernandez — 23240014
 * OBJETIVO: Iniciar la aplicación modular de MotoSOS en el ESP32.
 */
import { StrictMode } from 'react'
import { createRoot } from 'react-dom/client'
import { BrowserRouter } from 'react-router-dom'
import { startPwa } from '@/services/pwa'
import { PwaUpdateBanner } from '@/components/layout/PwaUpdateBanner'

import { App } from '@/app/App'
import { ThemeAppearance } from '@/components/layout/ThemeAppearance'
import { AuthProvider } from '@/features/auth/AuthContext'
import '@/styles/index.css'

startPwa()

createRoot(document.getElementById('root')!).render(
  <StrictMode>
    <ThemeAppearance />
    <PwaUpdateBanner />
    <BrowserRouter>
      <AuthProvider>
        <App />
      </AuthProvider>
    </BrowserRouter>
  </StrictMode>,
)
