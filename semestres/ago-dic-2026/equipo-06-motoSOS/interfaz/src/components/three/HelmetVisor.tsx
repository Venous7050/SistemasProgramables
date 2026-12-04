/*
 * PROYECTO: MotoSOS
 * MATERIA: Sistemas Programables
 * INTEGRANTES:
 * Alan Mauricio Martínez Coronado — 23240005
 * Emmanuel Alejandro García Silva — 23240007
 * Cristobal Guerrero Fernandez — 23240014
 * OBJETIVO: Presentar y gestionar el componente de interfaz Helmet Visor.
 */
import { useFrame } from '@react-three/fiber'
import { useMemo, useRef } from 'react'
import { CatmullRomCurve3, DoubleSide, MathUtils, type Group } from 'three'

import { createVisorGeometry, VISOR_LIMIT, visorPoint } from './helmetGeometry'
import type { HelmetView } from './helmetTypes'

export function HelmetVisor({
  view,
  compact,
  reducedMotion,
}: {
  view: HelmetView
  compact: boolean
  reducedMotion: boolean
}) {
  const geometry = useMemo(() => createVisorGeometry(compact), [compact])
  const group = useRef<Group>(null)
  const edges = useMemo(
    () =>
      [0, 1].map(
        (v) =>
          new CatmullRomCurve3(
            Array.from({ length: 81 }, (_, i) =>
              visorPoint(MathUtils.lerp(-VISOR_LIMIT, VISOR_LIMIT, i / 80), v),
            ),
          ),
      ),
    [],
  )

  useFrame((_, delta) => {
    if (!group.current) return
    const target = view === 'interior' ? -1.45 : 0
    group.current.rotation.x = reducedMotion
      ? target
      : MathUtils.damp(group.current.rotation.x, target, 7, delta)
    group.current.visible =
      view === 'exterior' || Math.abs(group.current.rotation.x - target) > 0.03
  })

  return (
    <group ref={group}>
      <mesh geometry={geometry} renderOrder={2}>
        <meshPhysicalMaterial
          color="#24343e"
          metalness={0.48}
          roughness={0.12}
          clearcoat={1}
          clearcoatRoughness={0.1}
          envMapIntensity={1.35}
          side={DoubleSide}
        />
      </mesh>
      {edges.map((curve, i) => (
        <mesh key={i}>
          <tubeGeometry args={[curve, compact ? 40 : 80, i === 0 ? 0.023 : 0.016, 8, false]} />
          <meshStandardMaterial color="#0c1015" roughness={0.5} />
        </mesh>
      ))}
    </group>
  )
}
