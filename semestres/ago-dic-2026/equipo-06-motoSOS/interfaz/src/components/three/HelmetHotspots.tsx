/*
 * PROYECTO: MotoSOS
 * MATERIA: Sistemas Programables
 * INTEGRANTES:
 * Alan Mauricio Martínez Coronado — 23240005
 * Emmanuel Alejandro García Silva — 23240007
 * Cristobal Guerrero Fernandez — 23240014
 * OBJETIVO: Presentar y gestionar el componente de interfaz Helmet Hotspots.
 */
import { Html } from '@react-three/drei'

type HelmetHotspotProps = {
  color: string
  label: string
  active: boolean
}

export function HelmetHotspot({ color, label, active }: HelmetHotspotProps) {
  return (
    <group position={[0, 0.18, 0.09]}>
      <mesh>
        <sphereGeometry args={[active ? 0.045 : 0.032, 14, 10]} />
        <meshStandardMaterial
          color={color}
          emissive={color}
          emissiveIntensity={active ? 2.4 : 1.2}
          toneMapped={false}
        />
      </mesh>
      <mesh scale={active ? 1.18 : 0.9}>
        <ringGeometry args={[0.065, 0.079, 24]} />
        <meshBasicMaterial color={color} transparent opacity={active ? 0.86 : 0.38} />
      </mesh>
      {active && (
        <Html
          center
          transform
          sprite
          position={[0, 0.17, 0]}
          distanceFactor={6}
          style={{ pointerEvents: 'none' }}
        >
          <div className="whitespace-nowrap rounded-md border border-white/10 bg-[#070b11]/90 px-1.5 py-1 text-[8px] font-bold text-white shadow-xl backdrop-blur-md">
            {label}
          </div>
        </Html>
      )}
    </group>
  )
}
