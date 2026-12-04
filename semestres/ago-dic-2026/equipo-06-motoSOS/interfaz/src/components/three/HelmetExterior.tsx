/*
 * PROYECTO: MotoSOS
 * MATERIA: Sistemas Programables
 * INTEGRANTES:
 * Alan Mauricio Martínez Coronado — 23240005
 * Emmanuel Alejandro García Silva — 23240007
 * Cristobal Guerrero Fernandez — 23240014
 * OBJETIVO: Presentar y gestionar el componente de interfaz Helmet Exterior.
 */
import { RoundedBox } from '@react-three/drei'
import { useMemo } from 'react'
import { CatmullRomCurve3, MathUtils, Quaternion, Vector3 } from 'three'

import type { EmergencyState } from '@/types/domain'

import { HelmetChin } from './HelmetChin'
import { HelmetShell } from './HelmetShell'
import { HelmetVisor } from './HelmetVisor'
import { shellNormal, shellPoint } from './helmetGeometry'
import { type HelmetComponentId, type HelmetView } from './helmetTypes'

type HelmetExteriorProps = {
  state: EmergencyState
  view: HelmetView
  compact: boolean
  reducedMotion: boolean
  selected: HelmetComponentId | null
  onSelect: (id: HelmetComponentId) => void
}

export function HelmetExterior({
  state,
  view,
  compact,
  reducedMotion,
  selected,
  onSelect,
}: HelmetExteriorProps) {
  const rearStrip = useMemo(
    () =>
      new CatmullRomCurve3(
        Array.from({ length: 40 }, (_, i) => {
          const a = MathUtils.lerp(Math.PI - 0.62, Math.PI + 0.62, i / 39)
          return shellPoint(a, 0.67).addScaledVector(shellNormal(a, 0.67), 0.019)
        }),
      ),
    [],
  )
  const antenna = useMemo(() => {
    const normal = shellNormal(Math.PI, 0.39)
    return {
      position: shellPoint(Math.PI, 0.39).addScaledVector(normal, 0.04),
      rotation: new Quaternion().setFromUnitVectors(new Vector3(0, 0, 1), normal),
    }
  }, [])
  const hingePositions = useMemo(
    () =>
      [-1, 1].map((side) => {
        const angle = side * 1.58
        const normal = shellNormal(angle, 0.52)
        return {
          position: shellPoint(angle, 0.52).addScaledVector(normal, 0.015),
          rotation: new Quaternion().setFromUnitVectors(new Vector3(0, 0, 1), normal),
        }
      }),
    [],
  )

  return (
    <group>
      <HelmetShell view={view} compact={compact} reducedMotion={reducedMotion} />
      <HelmetVisor view={view} compact={compact} reducedMotion={reducedMotion} />
      <HelmetChin view={view} compact={compact} />
      <mesh>
        <tubeGeometry args={[rearStrip, compact ? 36 : 64, 0.034, 8, false]} />
        <meshStandardMaterial
          color="#8d1c2c"
          emissive="#ee243a"
          emissiveIntensity={state === 'EMERGENCIA_CONFIRMADA' ? 1.7 : 0.32}
          roughness={0.35}
        />
      </mesh>
      <group
        position={antenna.position}
        quaternion={antenna.rotation}
        onClick={(event) => {
          event.stopPropagation()
          onSelect('antenna')
        }}
        onPointerOver={(event) => {
          event.stopPropagation()
          document.body.style.cursor = 'pointer'
        }}
        onPointerOut={() => {
          document.body.style.cursor = ''
        }}
      >
        <RoundedBox args={[0.29, 0.27, 0.045]} radius={0.025} smoothness={3}>
          <meshStandardMaterial
            color={selected === 'antenna' ? '#27bcc9' : '#12161b'}
            roughness={0.55}
          />
        </RoundedBox>
        <RoundedBox
          args={[0.235, 0.215, 0.035]}
          radius={0.018}
          smoothness={3}
          position={[0, 0, 0.03]}
        >
          <meshStandardMaterial color="#bcb8aa" roughness={0.45} metalness={0.12} />
        </RoundedBox>
      </group>
      {hingePositions.map((hinge, i) => (
        <group
          key={i}
          position={hinge.position}
          quaternion={hinge.rotation}
          visible={view === 'exterior'}
        >
          <mesh>
            <circleGeometry args={[0.09, 24]} />
            <meshStandardMaterial color="#161d24" metalness={0.35} roughness={0.48} />
          </mesh>
          <mesh position={[0, 0, 0.004]}>
            <ringGeometry args={[0.033, 0.04, 24]} />
            <meshStandardMaterial color="#626e78" metalness={0.7} roughness={0.35} />
          </mesh>
        </group>
      ))}
    </group>
  )
}
