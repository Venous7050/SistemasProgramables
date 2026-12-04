/*
 * PROYECTO: MotoSOS
 * MATERIA: Sistemas Programables
 * INTEGRANTES:
 * Alan Mauricio Martínez Coronado — 23240005
 * Emmanuel Alejandro García Silva — 23240007
 * Cristobal Guerrero Fernandez — 23240014
 * OBJETIVO: Presentar y gestionar el componente de interfaz Helmet Scene.
 */
import { Environment, Lightformer } from '@react-three/drei'
import { Canvas } from '@react-three/fiber'
import { useEffect, useMemo, useState, useRef } from 'react'

import { useReducedMotion } from '@/hooks/useReducedMotion'
import type { EmergencyState } from '@/types/domain'

import { HelmetControls } from './HelmetControls'
import { HelmetCamera } from './HelmetCamera'
import { HelmetGround } from './HelmetGround'
import { HelmetModel } from './HelmetModel'
import { HelmetStateEffects } from './HelmetStateEffects'
import { HelmetModuleChips } from './HelmetModuleChips'
import { HelmetFallback } from './HelmetFallback'
import {
  getHelmetComponent,
  HELMET_STATE_VISUALS,
  type HelmetComponentId,
  type HelmetComponentStatuses,
  type HelmetView,
} from './helmetTypes'

type HelmetSceneProps = {
  state: EmergencyState
  statuses?: HelmetComponentStatuses
  stale?: boolean
  onRecover?: () => void
}

function useCompactViewport() {
  const [compact, setCompact] = useState(() => window.matchMedia('(max-width: 639px)').matches)

  useEffect(() => {
    const media = window.matchMedia('(max-width: 639px)')
    const update = () => setCompact(media.matches)
    media.addEventListener('change', update)
    return () => media.removeEventListener('change', update)
  }, [])

  return compact
}

export default function HelmetScene({
  state,
  statuses = {},
  stale = state === 'DESCONECTADO',
  onRecover,
}: HelmetSceneProps) {
  const reducedMotion = useReducedMotion()
  const compact = useCompactViewport()
  const [visible, setVisible] = useState(!document.hidden)
  const [view, setView] = useState<HelmetView>('exterior')
  const [selected, setSelected] = useState<HelmetComponentId | null>(null)
  const [hovered, setHovered] = useState<HelmetComponentId | null>(null)
  const [autoRotate, setAutoRotate] = useState(!reducedMotion)
  const [controlsKey, setControlsKey] = useState(0)
  const visual = HELMET_STATE_VISUALS[state]
  const container = useRef<HTMLDivElement>(null)
  const [inViewport, setInViewport] = useState(typeof IntersectionObserver === 'undefined')
  const [canvas, setCanvas] = useState<HTMLCanvasElement | null>(null),
    [contextLost, setContextLost] = useState(false)
  useEffect(() => {
    if (!container.current || typeof IntersectionObserver === 'undefined') return
    const observer = new IntersectionObserver(
      (entries) => setInViewport(entries[0]?.isIntersecting === true),
      { threshold: 0.01 },
    )
    observer.observe(container.current)
    return () => observer.disconnect()
  }, [])
  useEffect(() => {
    if (!canvas) return
    const lost = (event: Event) => {
      event.preventDefault()
      setContextLost(true)
    }
    const restored = () => setContextLost(false)
    canvas.addEventListener('webglcontextlost', lost)
    canvas.addEventListener('webglcontextrestored', restored)
    return () => {
      canvas.removeEventListener('webglcontextlost', lost)
      canvas.removeEventListener('webglcontextrestored', restored)
    }
  }, [canvas])
  const selectedComponent = useMemo(
    () => getHelmetComponent(hovered ?? selected),
    [hovered, selected],
  )

  useEffect(() => {
    const update = () => setVisible(!document.hidden)
    document.addEventListener('visibilitychange', update)
    return () => document.removeEventListener('visibilitychange', update)
  }, [])

  useEffect(() => {
    if (reducedMotion) setAutoRotate(false)
  }, [reducedMotion])

  const changeView = (nextView: HelmetView) => {
    setView(nextView)
    setHovered(null)
    if (nextView === 'exterior') setSelected(null)
    setControlsKey((key) => key + 1)
  }

  const selectComponent = (id: HelmetComponentId) => {
    setSelected(id)
    if (id !== 'antenna') setView('interior')
  }

  return (
    <div
      ref={container}
      className="overflow-hidden bg-[var(--surface)]"
      aria-label={`Representación 3D del casco Moto-SOS: ${visual.label}`}
    >
      <HelmetControls
        view={view}
        autoRotate={autoRotate}
        reducedMotion={reducedMotion}
        onViewChange={changeView}
        onReset={() => {
          setSelected(null)
          setHovered(null)
          setControlsKey((key) => key + 1)
        }}
        onAutoRotateChange={setAutoRotate}
      />

      <div className="relative h-[360px] w-full sm:h-[430px]">
        <Canvas
          onCreated={({ gl }) => setCanvas(gl.domElement)}
          fallback={<HelmetFallback state={state} onRetry={onRecover} />}
          dpr={compact ? [1, 1.15] : [1, 1.55]}
          camera={{ position: [3.9, 1.55, 5.1], fov: compact ? 40 : 35, near: 0.1, far: 40 }}
          frameloop={
            !visible || !inViewport || contextLost
              ? 'never'
              : autoRotate && !reducedMotion && view === 'exterior'
                ? 'always'
                : 'demand'
          }
          gl={{ antialias: !compact, powerPreference: 'low-power', alpha: false }}
          onPointerMissed={() => {
            setSelected(null)
            setHovered(null)
          }}
        >
          <color attach="background" args={['#151d27']} />
          <ambientLight intensity={0.75} />
          <hemisphereLight args={['#f0f5ff', '#4b5665', 1]} />
          <directionalLight
            position={[-3, 5, 4]}
            intensity={state === 'DESCONECTADO' ? 0.9 : 1.7}
            color="#fff7ee"
          />
          <directionalLight position={[4, 2, -3]} intensity={1.4} color="#d9e6ff" />
          <directionalLight position={[2, 0, 5]} intensity={0.8} color="#e3e9f1" />
          <Environment resolution={compact ? 64 : 128} frames={1}>
            <Lightformer
              form="rect"
              intensity={3}
              position={[-3, 4, 2]}
              scale={[4, 5, 1]}
              target={[0, 0, 0]}
            />
            <Lightformer
              form="rect"
              intensity={2}
              position={[4, 2, -3]}
              scale={[2, 5, 1]}
              target={[0, 0, 0]}
            />
            <Lightformer
              form="rect"
              intensity={0.7}
              position={[0, 1, 5]}
              scale={[6, 1.5, 1]}
              target={[0, 0, 0]}
            />
          </Environment>

          <HelmetStateEffects state={state} reducedMotion={reducedMotion} />
          <HelmetModel
            state={state}
            view={view}
            compact={compact}
            reducedMotion={reducedMotion}
            selected={selected}
            hovered={hovered}
            onSelect={selectComponent}
            onHover={setHovered}
          />

          <HelmetGround />

          <HelmetCamera
            view={view}
            resetKey={controlsKey}
            reducedMotion={reducedMotion}
            autoRotate={autoRotate && visible && inViewport}
          />
        </Canvas>
        {contextLost && (
          <div className="absolute inset-0 z-20" role="alert">
            <HelmetFallback
              state={state}
              message="Se perdió el contexto WebGL"
              onRetry={onRecover}
            />
          </div>
        )}

        <div className="pointer-events-none absolute top-3 left-3 flex items-center gap-2 rounded-full border border-white/10 bg-[#070b11]/78 px-3 py-1.5 text-xs font-bold text-white shadow-lg backdrop-blur-md">
          <span
            className="h-2 w-2 rounded-full"
            style={{ backgroundColor: visual.accent, boxShadow: `0 0 12px ${visual.accent}` }}
          />
          {visual.label}
        </div>

        {state === 'DESCONECTADO' && (
          <div className="pointer-events-none absolute top-12 left-3 rounded-lg border border-white/10 bg-[#070b11]/78 px-3 py-2 text-xs text-slate-300 backdrop-blur-md">
            Telemetría no disponible
          </div>
        )}

        {selectedComponent && (
          <div
            className="absolute right-3 bottom-3 left-3 max-w-sm rounded-2xl border border-white/10 bg-[#070b11]/88 p-3 text-white shadow-2xl backdrop-blur-md sm:right-auto sm:p-4"
            aria-live="polite"
          >
            <div className="flex items-start gap-3">
              <span
                className="mt-1 h-2.5 w-2.5 shrink-0 rounded-full"
                style={{
                  backgroundColor: selectedComponent.accent,
                  boxShadow: `0 0 14px ${selectedComponent.accent}`,
                }}
              />
              <div>
                <p className="text-sm font-bold">{selectedComponent.name}</p>
                <p className="mt-1 text-xs leading-5 text-slate-300">
                  {selectedComponent.description}
                </p>
                {statuses[selectedComponent.id] && (
                  <p className="mt-2 text-xs font-bold text-teal-300">
                    Estado: {statuses[selectedComponent.id]}
                  </p>
                )}
              </div>
            </div>
          </div>
        )}

        <div className="pointer-events-none absolute right-3 top-3 hidden text-xs text-slate-300 sm:block">
          Arrastra para explorar · rueda para acercar
        </div>
      </div>

      {view === 'interior' && (
        <HelmetModuleChips
          stale={stale}
          state={state}
          statuses={statuses}
          selected={selected}
          onSelect={selectComponent}
        />
      )}
    </div>
  )
}
