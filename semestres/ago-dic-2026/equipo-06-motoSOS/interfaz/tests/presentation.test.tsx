/*
 * PROYECTO: MotoSOS
 * MATERIA: Sistemas Programables
 * INTEGRANTES:
 * Alan Mauricio Martínez Coronado — 23240005
 * Emmanuel Alejandro García Silva — 23240007
 * Cristobal Guerrero Fernandez — 23240014
 * OBJETIVO: Verificar presentation mediante pruebas automatizadas.
 */
import { fireEvent, render, screen, waitFor } from '@testing-library/react'
import { BellRing } from 'lucide-react'
import { describe, expect, it, vi } from 'vitest'

import { HardwareControlCard } from '@/components/ui/HardwareControlCard'
import { ShortId } from '@/components/ui/ShortId'
import { formatLabel, isEmptyMetric } from '@/utils/formatters'

describe('presentación sin alterar el contrato', () => {
  it('el interruptor solicita exactamente ON y OFF, indicando que es un estado solicitado', () => {
    const send = vi.fn()
    const { rerender } = render(
      <HardwareControlCard
        label="Buzzer"
        description="Alerta sonora"
        icon={BellRing}
        requested="OFF"
        busy={false}
        disabled={false}
        onChange={send}
      />,
    )
    fireEvent.click(screen.getByRole('switch', { name: 'Buzzer: solicitar ON' }))
    expect(send).toHaveBeenLastCalledWith('ON')
    rerender(
      <HardwareControlCard
        label="Buzzer"
        description="Alerta sonora"
        icon={BellRing}
        requested="ON"
        busy={false}
        disabled={false}
        onChange={send}
      />,
    )
    fireEvent.click(screen.getByRole('switch', { name: 'Buzzer: solicitar OFF' }))
    expect(send).toHaveBeenLastCalledWith('OFF')
    expect(screen.getByText('Estado solicitado')).toBeInTheDocument()
  })

  it('impide solicitar otra acción durante una sincronización o sin permiso', () => {
    const send = vi.fn()
    render(
      <HardwareControlCard
        label="Ventilador"
        description="Ventilación"
        icon={BellRing}
        requested="OFF"
        busy
        disabled
        onChange={send}
      />,
    )
    fireEvent.click(screen.getByRole('switch'))
    expect(send).not.toHaveBeenCalled()
    expect(screen.getByText('Sincronizando…')).toBeInTheDocument()
  })

  it('abrevia un ID en pantalla y copia el valor completo', async () => {
    const writeText = vi.fn().mockResolvedValue(undefined)
    Object.defineProperty(navigator, 'clipboard', { configurable: true, value: { writeText } })
    const id = '-P5EbmEXRyhc_kEmjeWi'
    render(<ShortId id={id} />)
    expect(screen.getByText(`#${id.slice(-6)}`)).toBeInTheDocument()
    fireEvent.click(screen.getByRole('button', { name: 'Copiar identificador completo' }))
    await waitFor(() => expect(writeText).toHaveBeenCalledWith(id))
  })

  it('humaniza constantes y conserva lecturas cero como datos reales', () => {
    expect(formatLabel('SIN_NMEA')).toBe('Sin señal satelital')
    expect(formatLabel('EMERGENCIA_CONFIRMADA')).toBe('Impacto confirmado')
    expect(formatLabel('SOLICITAR_COMANDO')).toBe('Comando remoto enviado')
    expect(isEmptyMetric('0.00 G')).toBe(false)
    expect(isEmptyMetric('Sin lectura')).toBe(true)
  })
})
