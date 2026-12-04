/*
 * PROYECTO: MotoSOS
 * MATERIA: Sistemas Programables
 * INTEGRANTES:
 * Alan Mauricio Martínez Coronado — 23240005
 * Emmanuel Alejandro García Silva — 23240007
 * Cristobal Guerrero Fernandez — 23240014
 * OBJETIVO: Presentar y gestionar el componente de interfaz Helmet Chin.
 */
import { useMemo } from 'react'
import { CatmullRomCurve3, MathUtils } from 'three'

import { shellNormal, shellPoint } from './helmetGeometry'
import type { HelmetView } from './helmetTypes'

// The chin volume belongs to the continuous shell. These are inset vent slits,
// following its curvature instead of adding a separate rectangular chin block.
export function HelmetChin({ view, compact }: { view: HelmetView; compact: boolean }) {
  const vents = useMemo(
    () =>
      [0.785, 0.825].flatMap((t) =>
        [-1, 1].map((side) => {
          const points = Array.from({ length: 18 }, (_, i) => {
            const angle = side * MathUtils.lerp(0.08, 0.31, i / 17)
            return shellPoint(angle, t).addScaledVector(shellNormal(angle, t), 0.008)
          })
          return new CatmullRomCurve3(points)
        }),
      ),
    [],
  )
  return (
    <group visible={view === 'exterior'}>
      {vents.map((curve, i) => (
        <mesh key={i}>
          <tubeGeometry args={[curve, compact ? 12 : 22, 0.022, 8, false]} />
          <meshStandardMaterial color="#080b10" roughness={0.68} />
        </mesh>
      ))}
    </group>
  )
}
