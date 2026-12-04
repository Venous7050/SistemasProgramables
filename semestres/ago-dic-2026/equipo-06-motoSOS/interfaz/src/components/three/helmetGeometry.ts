/*
 * PROYECTO: MotoSOS
 * MATERIA: Sistemas Programables
 * INTEGRANTES:
 * Alan Mauricio Martínez Coronado — 23240005
 * Emmanuel Alejandro García Silva — 23240007
 * Cristobal Guerrero Fernandez — 23240014
 * OBJETIVO: Presentar y gestionar el componente de interfaz helmet Geometry.
 */
import { BufferGeometry, Float32BufferAttribute, MathUtils, Vector3 } from 'three'

// Hand-shaped longitudinal sections, from crown to neck. +Z is the face opening.
// Each row is [height, half-width, front reach, rear reach]. The compact chin and
// rear sweep are independent profiles; no sphere, box or side extrusion is used.
const sections = [
  [1.18, 0, -0.15, -0.15],
  [1.13, 0.38, 0.22, -0.63],
  [0.96, 0.69, 0.55, -0.94],
  [0.7, 0.88, 0.77, -1.1],
  [0.37, 0.99, 0.92, -1.17],
  [0.04, 1.02, 1.03, -1.19],
  [-0.28, 0.98, 1.18, -1.16],
  [-0.61, 0.9, 1.24, -1.06],
  [-0.92, 0.77, 1.04, -0.88],
]

function profile(t: number, field: number) {
  const scaled = MathUtils.clamp(t, 0, 1) * (sections.length - 1)
  const index = Math.min(Math.floor(scaled), sections.length - 2)
  const f = scaled - index
  const a = sections[Math.max(0, index - 1)][field]
  const b = sections[index][field]
  const c = sections[index + 1][field]
  const d = sections[Math.min(sections.length - 1, index + 2)][field]
  const m0 = (c - a) * 0.5
  const m1 = (d - b) * 0.5
  return (
    (2 * f ** 3 - 3 * f ** 2 + 1) * b +
    (f ** 3 - 2 * f ** 2 + f) * m0 +
    (-2 * f ** 3 + 3 * f ** 2) * c +
    (f ** 3 - f ** 2) * m1
  )
}

export const VISOR_LIMIT = 1.47

export function aperture(angle: number) {
  const n = Math.min(1, Math.abs(angle) / VISOR_LIMIT)
  const taper = Math.sqrt(Math.max(0, 1 - n ** 4))
  const center = 0.535 - n * 0.015
  return { top: center - 0.15 * taper, bottom: center + 0.15 * taper }
}

export function shellPoint(angle: number, t: number, inset = 0): Vector3 {
  const cos = Math.cos(angle)
  const width = profile(t, 1)
  const front = profile(t, 2)
  const back = profile(t, 3)
  const middle = (front + back) * 0.5
  const length = (front - back) * 0.5
  // Slightly tucked front cheeks and a rising neck edge define the side silhouette.
  const x = Math.sin(angle) * width * (1 - 0.085 * Math.max(0, cos))
  const y = profile(t, 0) + 0.09 * (1 - Math.max(0, cos)) * t ** 8
  const z = middle + cos * length
  return new Vector3(x * (1 - inset), y * (1 - inset), z * (1 - inset))
}

export function shellNormal(angle: number, t: number) {
  if (t < 0.0001) return new Vector3(0, 1, 0)
  const tangent = shellPoint(angle + 0.0001, t).sub(shellPoint(angle - 0.0001, t))
  const down = shellPoint(angle, Math.min(1, t + 0.0001)).sub(
    shellPoint(angle, Math.max(0, t - 0.0001)),
  )
  return down.cross(tangent).normalize()
}

type SurfaceRange = 'complete' | 'cutaway'

// All patches sample the same surface and analytical normals. Shared boundaries
// therefore have identical positions and shading, including the visor/chin seam.
export function createShellGeometry(compact: boolean, inset = 0, range: SurfaceRange = 'complete') {
  const positions: number[] = []
  const normals: number[] = []
  const indices: number[] = []
  const around = compact ? 64 : 112
  const down = compact ? 26 : 42
  const startAngle = range === 'cutaway' ? 1.15 : -Math.PI
  const endAngle = range === 'cutaway' ? Math.PI * 2 - 1.15 : Math.PI

  const addPatch = (
    start: number,
    end: number,
    top: (a: number) => number,
    bottom: (a: number) => number,
    rows: number,
  ) => {
    const columns = Math.max(8, Math.ceil((around * (end - start)) / (Math.PI * 2)))
    const offset = positions.length / 3
    for (let row = 0; row <= rows; row++) {
      for (let col = 0; col <= columns; col++) {
        const a = MathUtils.lerp(start, end, col / columns)
        const t = MathUtils.lerp(top(a), bottom(a), row / rows)
        positions.push(...shellPoint(a, t, inset).toArray())
        normals.push(...shellNormal(a, t).toArray())
      }
    }
    for (let row = 0; row < rows; row++) {
      for (let col = 0; col < columns; col++) {
        const a = offset + row * (columns + 1) + col
        const b = a + columns + 1
        indices.push(a, b, a + 1, b, b + 1, a + 1)
      }
    }
  }

  if (range === 'cutaway') {
    addPatch(
      startAngle,
      endAngle,
      () => 0,
      () => 1,
      down,
    )
  } else {
    addPatch(
      -VISOR_LIMIT,
      VISOR_LIMIT,
      () => 0,
      (a) => aperture(a).top,
      down,
    )
    addPatch(
      -VISOR_LIMIT,
      VISOR_LIMIT,
      (a) => aperture(a).bottom,
      () => 1,
      down,
    )
    // Match the front patch's row positions at the temples to avoid T-junctions.
    const temple = aperture(VISOR_LIMIT).top
    addPatch(
      VISOR_LIMIT,
      Math.PI * 2 - VISOR_LIMIT,
      () => 0,
      () => temple,
      down,
    )
    addPatch(
      VISOR_LIMIT,
      Math.PI * 2 - VISOR_LIMIT,
      () => temple,
      () => 1,
      down,
    )
  }
  const geometry = new BufferGeometry()
  geometry.setAttribute('position', new Float32BufferAttribute(positions, 3))
  geometry.setAttribute('normal', new Float32BufferAttribute(normals, 3))
  geometry.setIndex(indices)
  geometry.computeBoundingSphere()
  return geometry
}

export function visorPoint(angle: number, v: number, offset = 0.018) {
  const edge = aperture(angle)
  const t = MathUtils.lerp(edge.top, edge.bottom, v)
  return shellPoint(angle, t).addScaledVector(shellNormal(angle, t), offset)
}

export function createVisorGeometry(compact: boolean) {
  const columns = compact ? 44 : 80
  const rows = compact ? 12 : 20
  const positions: number[] = []
  const normals: number[] = []
  const indices: number[] = []
  for (let row = 0; row <= rows; row++) {
    for (let col = 0; col <= columns; col++) {
      const angle = MathUtils.lerp(-VISOR_LIMIT, VISOR_LIMIT, col / columns)
      const edge = aperture(angle)
      positions.push(...visorPoint(angle, row / rows).toArray())
      normals.push(
        ...shellNormal(angle, MathUtils.lerp(edge.top, edge.bottom, row / rows)).toArray(),
      )
    }
  }
  for (let row = 0; row < rows; row++) {
    for (let col = 0; col < columns; col++) {
      const a = row * (columns + 1) + col
      const b = a + columns + 1
      indices.push(a, b, a + 1, b, b + 1, a + 1)
    }
  }
  const geometry = new BufferGeometry()
  geometry.setAttribute('position', new Float32BufferAttribute(positions, 3))
  geometry.setAttribute('normal', new Float32BufferAttribute(normals, 3))
  geometry.setIndex(indices)
  return geometry
}

export function surfacePath(start: number, end: number, t: number, inset = 0, segments = 64) {
  return Array.from({ length: segments + 1 }, (_, i) =>
    shellPoint(MathUtils.lerp(start, end, i / segments), t, inset),
  )
}
