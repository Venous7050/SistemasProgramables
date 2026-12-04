/*
 * PROYECTO: MotoSOS
 * MATERIA: Sistemas Programables
 * INTEGRANTES:
 * Alan Mauricio Martínez Coronado — 23240005
 * Emmanuel Alejandro García Silva — 23240007
 * Cristobal Guerrero Fernandez — 23240014
 * OBJETIVO: Presentar y gestionar el componente de interfaz Helmet Model.
 */
import { useFrame } from '@react-three/fiber'
import { useRef } from 'react'
import { MathUtils, type Group } from 'three'

import type { EmergencyState } from '@/types/domain'

import { HelmetExterior } from './HelmetExterior'
import { HelmetInterior } from './HelmetInterior'
import type { HelmetComponentId, HelmetView } from './helmetTypes'

type HelmetModelProps = {
  state: EmergencyState
  view: HelmetView
  compact: boolean
  reducedMotion: boolean
  selected: HelmetComponentId | null
  hovered: HelmetComponentId | null
  onSelect: (id: HelmetComponentId) => void
  onHover: (id: HelmetComponentId | null) => void
}

export function HelmetModel({
  state,
  view,
  compact,
  reducedMotion,
  selected,
  hovered,
  onSelect,
  onHover,
}: HelmetModelProps) {
  const group = useRef<Group>(null)

  useFrame((_, delta) => {
    if (!group.current) return
    const targetY = 0
    const targetX = 0
    group.current.rotation.y = reducedMotion
      ? targetY
      : MathUtils.damp(group.current.rotation.y, targetY, 4.2, delta)
    group.current.rotation.x = reducedMotion
      ? targetX
      : MathUtils.damp(group.current.rotation.x, targetX, 4.2, delta)
  })

  return (
    <group ref={group}>
      <HelmetExterior
        state={state}
        view={view}
        compact={compact}
        reducedMotion={reducedMotion}
        selected={selected}
        onSelect={onSelect}
      />
      <HelmetInterior
        view={view}
        compact={compact}
        reducedMotion={reducedMotion}
        selected={selected}
        hovered={hovered}
        onSelect={onSelect}
        onHover={onHover}
      />
    </group>
  )
}
