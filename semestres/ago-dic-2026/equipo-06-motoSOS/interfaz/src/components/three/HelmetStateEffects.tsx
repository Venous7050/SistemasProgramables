/*
 * PROYECTO: MotoSOS
 * MATERIA: Sistemas Programables
 * INTEGRANTES:
 * Alan Mauricio Martínez Coronado — 23240005
 * Emmanuel Alejandro García Silva — 23240007
 * Cristobal Guerrero Fernandez — 23240014
 * OBJETIVO: Presentar y gestionar el componente de interfaz Helmet State Effects.
 */
import { useFrame } from '@react-three/fiber'
import { useRef } from 'react'
import type { Mesh, PointLight } from 'three'

import type { EmergencyState } from '@/types/domain'

import { HELMET_STATE_VISUALS } from './helmetTypes'

export function HelmetStateEffects({
  state,
  reducedMotion,
}: {
  state: EmergencyState
  reducedMotion: boolean
}) {
  const light = useRef<PointLight>(null)
  const ring = useRef<Mesh>(null)
  const visual = HELMET_STATE_VISUALS[state]
  const pulses = state === 'ALERTA_PENDIENTE' || state === 'EMERGENCIA_CONFIRMADA'

  useFrame(({ clock }) => {
    if (!light.current || !ring.current) return
    const wave = pulses && !reducedMotion ? (Math.sin(clock.elapsedTime * 3.1) + 1) / 2 : 0.25
    light.current.intensity = visual.intensity * (1.2 + wave * 0.85)
    const scale = 1 + wave * (state === 'EMERGENCIA_CONFIRMADA' ? 0.08 : 0.04)
    ring.current.scale.setScalar(scale)
  })

  return (
    <group>
      <pointLight
        ref={light}
        position={[-2.5, 0.65, 2.3]}
        color={visual.accent}
        intensity={visual.intensity}
        distance={7}
      />
      <mesh ref={ring} rotation={[-Math.PI / 2, 0, 0]} position={[0, -0.955, 0]}>
        <ringGeometry args={[1.69, 1.699, 96]} />
        <meshBasicMaterial
          color={visual.accent}
          transparent
          opacity={visual.muted ? 0.12 : 0.24}
          toneMapped={false}
        />
      </mesh>
    </group>
  )
}
