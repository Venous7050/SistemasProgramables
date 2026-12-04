/*
 * PROYECTO: MotoSOS
 * MATERIA: Sistemas Programables
 * INTEGRANTES:
 * Alan Mauricio Martínez Coronado — 23240005
 * Emmanuel Alejandro García Silva — 23240007
 * Cristobal Guerrero Fernandez — 23240014
 * OBJETIVO: Presentar y gestionar el componente de interfaz Helmet Interior.
 */
import { Line, RoundedBox } from '@react-three/drei'
import { type ThreeEvent, useFrame } from '@react-three/fiber'
import { type ReactNode, useEffect, useMemo, useRef } from 'react'
import { CatmullRomCurve3, DoubleSide, MathUtils, Quaternion, Vector3, type Group } from 'three'

import { HelmetHotspot } from './HelmetHotspots'
import { createShellGeometry, shellNormal, shellPoint } from './helmetGeometry'
import {
  HELMET_COMPONENTS,
  type HelmetComponentDefinition,
  type HelmetComponentId,
  type HelmetView,
} from './helmetTypes'

function Board({
  size,
  color,
  children,
}: {
  size: [number, number, number]
  color: string
  children?: ReactNode
}) {
  return (
    <group>
      <RoundedBox args={size} radius={0.025} smoothness={3}>
        <meshStandardMaterial color={color} metalness={0.22} roughness={0.48} />
      </RoundedBox>
      {children}
    </group>
  )
}

function ModuleGeometry({
  id,
  accent,
  compact,
}: {
  id: HelmetComponentId
  accent: string
  compact: boolean
}) {
  const detailSegments = compact ? 12 : 20

  switch (id) {
    case 'buzzer':
      return (
        <group rotation={[Math.PI / 2, 0, 0]}>
          <mesh>
            <cylinderGeometry args={[0.12, 0.12, 0.075, detailSegments]} />
            <meshStandardMaterial color="#16191e" metalness={0.35} roughness={0.4} />
          </mesh>
          <mesh position={[0, 0.042, 0]}>
            <cylinderGeometry args={[0.055, 0.055, 0.008, detailSegments]} />
            <meshStandardMaterial color={accent} emissive={accent} emissiveIntensity={0.3} />
          </mesh>
        </group>
      )
    case 'vibrator':
      return (
        <group rotation={[0, 0, -0.18]}>
          <mesh rotation={[Math.PI / 2, 0, 0]}>
            <cylinderGeometry args={[0.055, 0.055, 0.27, detailSegments]} />
            <meshStandardMaterial color="#aab2bd" metalness={0.82} roughness={0.28} />
          </mesh>
          <mesh position={[0, 0.145, 0]}>
            <sphereGeometry args={[0.058, detailSegments, 10]} />
            <meshStandardMaterial color={accent} metalness={0.6} roughness={0.32} />
          </mesh>
        </group>
      )
    case 'max30102':
      return (
        <Board size={[0.2, 0.34, 0.055]} color="#8d2635">
          <mesh position={[0, 0.045, 0.035]}>
            <boxGeometry args={[0.1, 0.1, 0.025]} />
            <meshStandardMaterial color="#191d23" metalness={0.48} roughness={0.35} />
          </mesh>
          {[-0.035, 0.035].map((x) => (
            <mesh key={x} position={[x, 0.045, 0.052]}>
              <sphereGeometry args={[0.018, 10, 8]} />
              <meshStandardMaterial color={accent} emissive={accent} emissiveIntensity={0.8} />
            </mesh>
          ))}
        </Board>
      )
    case 'fan':
      return (
        <group>
          <mesh rotation={[Math.PI / 2, 0, 0]}>
            <cylinderGeometry args={[0.17, 0.17, 0.075, detailSegments]} />
            <meshStandardMaterial color="#202a34" metalness={0.3} roughness={0.42} />
          </mesh>
          {[0, 1, 2, 3].map((blade) => (
            <RoundedBox
              key={blade}
              args={[0.05, 0.13, 0.025]}
              radius={0.018}
              smoothness={2}
              position={[
                Math.cos((blade * Math.PI) / 2) * 0.07,
                Math.sin((blade * Math.PI) / 2) * 0.07,
                0.052,
              ]}
              rotation={[0, 0, (blade * Math.PI) / 2 + 0.38]}
            >
              <meshStandardMaterial color={accent} metalness={0.34} roughness={0.38} />
            </RoundedBox>
          ))}
          <mesh position={[0, 0, 0.068]}>
            <cylinderGeometry args={[0.035, 0.035, 0.02, 12]} />
            <meshStandardMaterial color="#c9d1da" metalness={0.72} roughness={0.24} />
          </mesh>
        </group>
      )
    case 'temperature':
      return (
        <group>
          <Board size={[0.2, 0.13, 0.045]} color="#1f6570">
            <mesh position={[0.045, 0, 0.038]}>
              <boxGeometry args={[0.05, 0.065, 0.025]} />
              <meshStandardMaterial color="#171c23" />
            </mesh>
          </Board>
          <mesh position={[-0.15, 0, 0]} rotation={[0, 0, Math.PI / 2]}>
            <cylinderGeometry args={[0.014, 0.014, 0.15, 8]} />
            <meshStandardMaterial color={accent} metalness={0.5} roughness={0.3} />
          </mesh>
        </group>
      )
    case 'gps':
      return (
        <Board size={[0.3, 0.27, 0.055]} color="#275b48">
          <RoundedBox
            args={[0.2, 0.19, 0.035]}
            radius={0.02}
            smoothness={2}
            position={[0, 0.015, 0.045]}
          >
            <meshPhysicalMaterial color="#e1ded2" roughness={0.4} clearcoat={0.2} />
          </RoundedBox>
        </Board>
      )
    case 'esp32':
      return (
        <Board size={[0.46, 0.25, 0.06]} color="#236f88">
          <mesh position={[0.045, 0, 0.045]}>
            <boxGeometry args={[0.16, 0.14, 0.035]} />
            <meshStandardMaterial color="#111820" metalness={0.48} roughness={0.34} />
          </mesh>
          <mesh position={[-0.15, 0, 0.044]}>
            <boxGeometry args={[0.1, 0.18, 0.028]} />
            <meshStandardMaterial color="#c8cbd0" metalness={0.7} roughness={0.24} />
          </mesh>
          {[-1, 1].map((side) => (
            <mesh key={side} position={[0, side * 0.112, 0.022]}>
              <boxGeometry args={[0.39, 0.012, 0.035]} />
              <meshStandardMaterial color="#d5b15e" metalness={0.6} roughness={0.32} />
            </mesh>
          ))}
        </Board>
      )
    case 'mpu':
      return (
        <Board size={[0.26, 0.2, 0.05]} color="#544398">
          <mesh position={[0, 0, 0.04]}>
            <boxGeometry args={[0.11, 0.11, 0.035]} />
            <meshStandardMaterial color="#131820" metalness={0.52} roughness={0.3} />
          </mesh>
          {[
            [-0.095, -0.065],
            [-0.095, 0.065],
            [0.095, -0.065],
            [0.095, 0.065],
          ].map(([x, y]) => (
            <mesh key={`${x}-${y}`} position={[x, y, 0.036]}>
              <sphereGeometry args={[0.014, 8, 6]} />
              <meshStandardMaterial color={accent} emissive={accent} emissiveIntensity={0.28} />
            </mesh>
          ))}
        </Board>
      )
    default:
      return null
  }
}

// Wall coordinates preserve the photograph's left/right and upper/lower order.
// Boards sit on the inset shell and face into the cavity, not onto a flat board.
const mounts: Partial<Record<HelmetComponentId, [number, number]>> = {
  buzzer: [3.92, 0.43],
  vibrator: [2.36, 0.43],
  fan: [4.45, 0.65],
  max30102: [1.83, 0.65],
  temperature: [4.15, 0.88],
  gps: [3.46, 0.85],
  esp32: [Math.PI, 0.99],
  mpu: [2.4, 0.87],
}

function componentMount(id: HelmetComponentId) {
  const [angle, t] = mounts[id] ?? [Math.PI, 0.5]
  const normal = shellNormal(angle, t).negate()
  return {
    position: shellPoint(angle, t, 0.13).addScaledVector(normal, 0.035),
    rotation: new Quaternion().setFromUnitVectors(new Vector3(0, 0, 1), normal),
  }
}

type InteractiveModuleProps = {
  component: HelmetComponentDefinition
  compact: boolean
  active: boolean
  hovered: boolean
  reducedMotion: boolean
  onSelect: (id: HelmetComponentId) => void
  onHover: (id: HelmetComponentId | null) => void
}

function InteractiveModule({
  component,
  compact,
  active,
  hovered,
  reducedMotion,
  onSelect,
  onHover,
}: InteractiveModuleProps) {
  const group = useRef<Group>(null)
  const mount = useMemo(() => componentMount(component.id), [component.id])

  useFrame((_, delta) => {
    if (!group.current) return
    const target = active ? 1.16 : hovered ? 1.08 : 1
    const scale = reducedMotion ? target : MathUtils.damp(group.current.scale.x, target, 9, delta)
    group.current.scale.setScalar(scale)
  })

  const stopAndSelect = (event: ThreeEvent<MouseEvent>) => {
    event.stopPropagation()
    onSelect(component.id)
  }

  return (
    <group
      ref={group}
      name={`helmet-module-${component.id}`}
      position={mount.position}
      quaternion={mount.rotation}
      onClick={stopAndSelect}
      onPointerOver={(event) => {
        event.stopPropagation()
        document.body.style.cursor = 'pointer'
        onHover(component.id)
      }}
      onPointerOut={() => {
        document.body.style.cursor = ''
        onHover(null)
      }}
    >
      <ModuleGeometry id={component.id} accent={component.accent} compact={compact} />
      <HelmetHotspot
        color={component.accent}
        label={component.shortName}
        active={active || hovered}
      />
    </group>
  )
}

type HelmetInteriorProps = {
  view: HelmetView
  compact: boolean
  reducedMotion: boolean
  selected: HelmetComponentId | null
  hovered: HelmetComponentId | null
  onSelect: (id: HelmetComponentId) => void
  onHover: (id: HelmetComponentId | null) => void
}

export function HelmetInterior({
  view,
  compact,
  reducedMotion,
  selected,
  hovered,
  onSelect,
  onHover,
}: HelmetInteriorProps) {
  const group = useRef<Group>(null)
  const interiorComponents = HELMET_COMPONENTS.filter((component) => component.id !== 'antenna')
  const lining = useMemo(() => createShellGeometry(compact, 0.11, 'cutaway'), [compact])
  const cutEdges = useMemo(
    () =>
      [1.15, Math.PI * 2 - 1.15].map(
        (angle) =>
          new CatmullRomCurve3(
            Array.from({ length: 36 }, (_, i) => shellPoint(angle, i / 35, 0.055)),
          ),
      ),
    [],
  )
  const wires = useMemo(
    () =>
      HELMET_COMPONENTS.filter((c) => c.id !== 'antenna' && c.id !== 'esp32').map((c) => {
        const [targetAngle, targetT] = mounts[c.id]!
        return {
          id: c.id,
          points: Array.from({ length: 28 }, (_, i) => {
            const u = i / 27
            return shellPoint(
              MathUtils.lerp(Math.PI, targetAngle, u),
              MathUtils.lerp(0.99, targetT, u),
              0.13,
            )
          }),
        }
      }),
    [],
  )

  useEffect(() => () => void (document.body.style.cursor = ''), [])

  useFrame((_, delta) => {
    if (!group.current) return
    const target = view === 'interior' ? 1 : 0.96
    const scale = reducedMotion ? target : MathUtils.damp(group.current.scale.x, target, 5.5, delta)
    group.current.scale.setScalar(scale)
    const targetZ = 0
    group.current.position.z = reducedMotion
      ? targetZ
      : MathUtils.damp(group.current.position.z, targetZ, 5, delta)
  })

  return (
    <group ref={group} visible={view === 'interior'}>
      <mesh geometry={lining}>
        <meshStandardMaterial color="#c4c0b5" roughness={0.97} side={DoubleSide} />
      </mesh>
      {cutEdges.map((curve, i) => (
        <mesh key={i}>
          <tubeGeometry args={[curve, compact ? 24 : 40, 0.055, 8, false]} />
          <meshStandardMaterial color="#d9d5c8" roughness={0.98} />
        </mesh>
      ))}

      {wires.map((wire) => (
        <Line
          key={wire.id}
          points={wire.points}
          color={wire.id === selected ? '#278896' : '#555a59'}
          lineWidth={wire.id === selected ? 1.8 : 0.8}
        />
      ))}

      {interiorComponents.map((component) => (
        <InteractiveModule
          key={component.id}
          component={component}
          compact={compact}
          reducedMotion={reducedMotion}
          active={selected === component.id}
          hovered={hovered === component.id}
          onSelect={onSelect}
          onHover={onHover}
        />
      ))}
    </group>
  )
}
