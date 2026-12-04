/*
 * PROYECTO: MotoSOS
 * MATERIA: Sistemas Programables
 * INTEGRANTES:
 * Alan Mauricio Martínez Coronado — 23240005
 * Emmanuel Alejandro García Silva — 23240007
 * Cristobal Guerrero Fernandez — 23240014
 * OBJETIVO: Presentar y gestionar el componente de interfaz Live Telemetry Chart.
 */
import { useEffect, useState } from 'react'
import {
  CartesianGrid,
  Line,
  LineChart,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from 'recharts'
import type { Telemetry } from '@/types/domain'
type Sample = {
  timestamp: number
  time: string
  fuerzaG?: number
  bpm?: number
  temperatura?: number
}
const metrics = {
  temperatura: { label: 'Temperatura', unit: '°C' },
  bpm: { label: 'Pulso', unit: 'BPM' },
  fuerzaG: { label: 'Fuerza resultante', unit: 'G' },
}
type Metric = keyof typeof metrics
export function LiveTelemetryChart({ telemetry }: { telemetry: Telemetry | null }) {
  const [samples, setSamples] = useState<Sample[]>([]),
    [metric, setMetric] = useState<Metric>('temperatura')
  useEffect(() => {
    if (!telemetry?.ultima_actualizacion) return
    const timestamp = telemetry.ultima_actualizacion
    setSamples((current) =>
      current.at(-1)?.timestamp === timestamp
        ? current
        : [
            ...current,
            {
              timestamp,
              time: new Date(timestamp).toLocaleTimeString('es-MX', {
                hour: '2-digit',
                minute: '2-digit',
                second: '2-digit',
              }),
              fuerzaG: telemetry.fuerza_g,
              bpm: telemetry.bpm && telemetry.bpm > 0 ? telemetry.bpm : undefined,
              temperatura: telemetry.temperatura,
            },
          ].slice(-18),
    )
  }, [telemetry])
  const selected = metrics[metric]
  return (
    <div>
      <div className="mt-4 flex flex-wrap gap-2" role="group" aria-label="Métrica de la tendencia">
        {Object.entries(metrics).map(([key, value]) => (
          <button
            key={key}
            type="button"
            aria-pressed={metric === key}
            className={`button !min-h-9 !px-3 !py-1.5 !text-xs ${metric === key ? 'button-primary' : 'button-secondary'}`}
            onClick={() => setMetric(key as Metric)}
          >
            {value.label} · {value.unit}
          </button>
        ))}
      </div>
      <p className="muted mt-3 text-xs" aria-live="polite">
        {selected.label} ({selected.unit}) · {samples.length} de hasta 18 actualizaciones de esta
        sesión.
      </p>
      {samples.length < 2 || !samples.some((sample) => typeof sample[metric] === 'number') ? (
        <div className="flex min-h-28 items-center justify-center py-5 text-center">
          <p className="muted max-w-sm text-sm">
            {samples.length < 2
              ? 'La tendencia aparecerá al recibir dos actualizaciones reales.'
              : 'No hay lecturas válidas de esta métrica en las muestras recibidas.'}
          </p>
        </div>
      ) : (
        <>
          <div
            className="mt-3 h-56 w-full"
            aria-label={`Tendencia de ${selected.label}, unidad ${selected.unit}`}
          >
            <ResponsiveContainer width="100%" height="100%">
              <LineChart data={samples} margin={{ top: 12, right: 12, left: -18, bottom: 0 }}>
                <CartesianGrid stroke="var(--line)" strokeDasharray="4 4" vertical={false} />
                <XAxis dataKey="time" stroke="var(--muted)" tick={{ fontSize: 11 }} />
                <YAxis
                  stroke="var(--muted)"
                  tick={{ fontSize: 11 }}
                  unit={` ${selected.unit}`}
                  width={65}
                />
                <Tooltip
                  contentStyle={{
                    background: 'var(--surface)',
                    border: '1px solid var(--line)',
                    borderRadius: 12,
                  }}
                  formatter={(value) => [
                    `${value ?? 'Sin lectura'} ${selected.unit}`,
                    selected.label,
                  ]}
                />
                <Line
                  type="monotone"
                  dataKey={metric}
                  name={selected.label}
                  stroke="var(--cyan)"
                  dot={false}
                  strokeWidth={2}
                  connectNulls={false}
                />
              </LineChart>
            </ResponsiveContainer>
          </div>
          <p className="muted mt-1 text-xs">
            Periodo: {samples[0]?.time} – {samples.at(-1)?.time}
          </p>
        </>
      )}
    </div>
  )
}
