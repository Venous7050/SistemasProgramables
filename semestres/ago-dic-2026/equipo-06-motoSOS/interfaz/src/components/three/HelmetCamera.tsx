/*
 * PROYECTO: MotoSOS
 * MATERIA: Sistemas Programables
 * INTEGRANTES:
 * Alan Mauricio Martínez Coronado — 23240005
 * Emmanuel Alejandro García Silva — 23240007
 * Cristobal Guerrero Fernandez — 23240014
 * OBJETIVO: Presentar y gestionar el componente de interfaz Helmet Camera.
 */
import { OrbitControls } from '@react-three/drei'
import { useFrame, useThree } from '@react-three/fiber'
import { useEffect, useRef } from 'react'
import { Vector3 } from 'three'
import type { OrbitControls as OrbitControlsImpl } from 'three-stdlib'

import type { HelmetView } from './helmetTypes'

export function HelmetCamera({
  view,
  resetKey,
  autoRotate,
  reducedMotion,
}: {
  view: HelmetView
  resetKey: number
  autoRotate: boolean
  reducedMotion: boolean
}) {
  const { camera, invalidate } = useThree()
  const controls = useRef<OrbitControlsImpl>(null)
  const destination = useRef(new Vector3(3.9, 1.55, 5.1))
  const moving = useRef(false)

  useEffect(() => {
    if (view === 'interior') destination.current.set(0.6, 1.1, 5.8)
    else destination.current.set(3.9, 1.55, 5.1)
    moving.current = true
    if (controls.current) controls.current.target.set(0, 0.04, 0)
    invalidate()
  }, [view, resetKey, invalidate])

  useFrame((_, delta) => {
    if (!moving.current) return
    camera.position.lerp(destination.current, reducedMotion ? 1 : 1 - Math.exp(-9 * delta))
    controls.current?.update()
    if (camera.position.distanceToSquared(destination.current) < 0.00001) moving.current = false
    else invalidate()
  })

  return (
    <OrbitControls
      ref={controls}
      makeDefault
      enablePan={false}
      enableDamping={!reducedMotion}
      dampingFactor={0.08}
      minDistance={4}
      maxDistance={8}
      minPolarAngle={0.42}
      maxPolarAngle={2.35}
      autoRotate={autoRotate && view === 'exterior' && !reducedMotion}
      autoRotateSpeed={0.27}
      target={[0, 0.04, 0]}
      onStart={() => {
        moving.current = false
      }}
    />
  )
}
