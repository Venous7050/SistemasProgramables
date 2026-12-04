/*
 * PROYECTO: MotoSOS
 * MATERIA: Sistemas Programables
 * INTEGRANTES:
 * Alan Mauricio Martínez Coronado — 23240005
 * Emmanuel Alejandro García Silva — 23240007
 * Cristobal Guerrero Fernandez — 23240014
 * OBJETIVO: Implementar Not Found Page en Interfaz\src\app.
 */
import { Link } from 'react-router-dom'

import { Button } from '@/components/ui/Button'
import { Card } from '@/components/ui/Card'
import { EmptyState } from '@/components/ui/EmptyState'

export function NotFoundPage() {
  return (
    <div className="page">
      <Card>
        <EmptyState
          title="Ruta no encontrada"
          message="La sección solicitada no existe o fue movida."
          action={
            <Link to="/dashboard">
              <Button>Volver al dashboard</Button>
            </Link>
          }
        />
      </Card>
    </div>
  )
}
