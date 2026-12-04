/*
 * PROYECTO: MotoSOS
 * MATERIA: Sistemas Programables
 * INTEGRANTES:
 * Alan Mauricio Martínez Coronado — 23240005
 * Emmanuel Alejandro García Silva — 23240007
 * Cristobal Guerrero Fernandez — 23240014
 * OBJETIVO: Presentar y gestionar el componente de interfaz Helmet Ground.
 */
import { useEffect, useMemo } from 'react'
import { CanvasTexture } from 'three'

// A local radial texture avoids a full shadow render pass and hard planar edges.
export function HelmetGround() {
  const shadow = useMemo(() => {
    const canvas = document.createElement('canvas')
    canvas.width = canvas.height = 128
    const context = canvas.getContext('2d')!
    const gradient = context.createRadialGradient(64, 64, 4, 64, 64, 64)
    gradient.addColorStop(0, 'rgba(0,0,0,0.45)')
    gradient.addColorStop(0.4, 'rgba(0,0,0,0.24)')
    gradient.addColorStop(1, 'rgba(0,0,0,0)')
    context.fillStyle = gradient
    context.fillRect(0, 0, 128, 128)
    return new CanvasTexture(canvas)
  }, [])
  useEffect(() => () => shadow.dispose(), [shadow])
  return (
    <mesh name="helmet-ground" rotation={[-Math.PI / 2, 0, 0]} position={[0, -0.965, 0]}>
      <planeGeometry args={[4.2, 4.6]} />
      <meshBasicMaterial map={shadow} transparent depthWrite={false} toneMapped={false} />
    </mesh>
  )
}
