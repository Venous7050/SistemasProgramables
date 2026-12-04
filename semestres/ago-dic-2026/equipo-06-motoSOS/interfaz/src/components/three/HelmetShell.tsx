/*
 * PROYECTO: MotoSOS
 * MATERIA: Sistemas Programables
 * INTEGRANTES:
 * Alan Mauricio Martínez Coronado — 23240005
 * Emmanuel Alejandro García Silva — 23240007
 * Cristobal Guerrero Fernandez — 23240014
 * OBJETIVO: Presentar y gestionar el componente de interfaz Helmet Shell.
 */
import { useFrame } from '@react-three/fiber'
import { useMemo, useRef } from 'react'
import { CatmullRomCurve3, DoubleSide, MathUtils, type MeshPhysicalMaterial } from 'three'

import { createShellGeometry, surfacePath } from './helmetGeometry'
import type { HelmetView } from './helmetTypes'

export function HelmetShell({
  view,
  compact,
  reducedMotion,
}: {
  view: HelmetView
  compact: boolean
  reducedMotion: boolean
}) {
  const geometry = useMemo(() => createShellGeometry(compact), [compact])
  const cutaway = useMemo(() => createShellGeometry(compact, 0, 'cutaway'), [compact])
  const material = useRef<MeshPhysicalMaterial>(null)
  const rim = useMemo(() => new CatmullRomCurve3(surfacePath(-Math.PI, Math.PI, 1)), [])

  useFrame((_, delta) => {
    if (!material.current) return
    const target = view === 'interior' ? 0 : 1
    material.current.opacity = reducedMotion
      ? target
      : MathUtils.damp(material.current.opacity, target, 8, delta)
    material.current.visible = material.current.opacity > 0.005
  })

  return (
    <group>
      <mesh geometry={geometry}>
        <meshPhysicalMaterial
          ref={material}
          color="#33373c"
          metalness={0.22}
          roughness={0.4}
          clearcoat={0.3}
          clearcoatRoughness={0.38}
          envMapIntensity={1.05}
          transparent
          depthWrite={view === 'exterior'}
          side={DoubleSide}
        />
      </mesh>
      <mesh geometry={cutaway} visible={view === 'interior'}>
        <meshPhysicalMaterial
          color="#33373c"
          metalness={0.22}
          roughness={0.4}
          clearcoat={0.3}
          side={DoubleSide}
        />
      </mesh>
      <mesh>
        <tubeGeometry args={[rim, compact ? 64 : 100, 0.036, 8, false]} />
        <meshStandardMaterial color="#11151a" roughness={0.68} />
      </mesh>
    </group>
  )
}
