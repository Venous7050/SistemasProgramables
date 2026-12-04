/*
 * PROYECTO: MotoSOS
 * MATERIA: Sistemas Programables
 * INTEGRANTES:
 * Alan Mauricio Martínez Coronado — 23240005
 * Emmanuel Alejandro García Silva — 23240007
 * Cristobal Guerrero Fernandez — 23240014
 * OBJETIVO: Verificar helmet geometry mediante pruebas automatizadas.
 */
import { describe, expect, it } from 'vitest'

import {
  aperture,
  createShellGeometry,
  createVisorGeometry,
  shellPoint,
  visorPoint,
  VISOR_LIMIT,
} from '@/components/three/helmetGeometry'

describe('geometría del casco', () => {
  it.each([true, false])(
    'genera superficies finitas con normales unitarias (compacto=%s)',
    (compact) => {
      for (const geometry of [
        createShellGeometry(compact),
        createShellGeometry(compact, 0.11, 'cutaway'),
        createVisorGeometry(compact),
      ]) {
        const positions = geometry.getAttribute('position')
        const normals = geometry.getAttribute('normal')
        expect(geometry.index!.count / 3).toBeLessThan(22_000)
        for (let i = 0; i < positions.count; i++) {
          expect(Number.isFinite(positions.getX(i) + positions.getY(i) + positions.getZ(i))).toBe(
            true,
          )
          expect(Math.hypot(normals.getX(i), normals.getY(i), normals.getZ(i))).toBeCloseTo(1, 4)
        }
        geometry.dispose()
      }
    },
  )

  it('conserva simetría y una profundidad compacta respecto a su altura', () => {
    const geometry = createShellGeometry(false)
    geometry.computeBoundingBox()
    const box = geometry.boundingBox!
    const ratio = (box.max.z - box.min.z) / (box.max.y - box.min.y)
    expect(ratio).toBeGreaterThan(1.08)
    expect(ratio).toBeLessThan(1.22)
    for (const angle of [0.3, 0.8, 1.8, 2.6]) {
      const left = shellPoint(-angle, 0.7)
      const right = shellPoint(angle, 0.7)
      expect(left.x).toBeCloseTo(-right.x, 6)
      expect(left.z).toBeCloseTo(right.z, 6)
    }
    geometry.dispose()
  })

  it('el visor sigue la abertura con una separación uniforme sin atravesar la carcasa', () => {
    for (const a of [-VISOR_LIMIT, -0.8, 0, 0.8, VISOR_LIMIT]) {
      const edge = aperture(a)
      expect(visorPoint(a, 0).distanceTo(shellPoint(a, edge.top))).toBeCloseTo(0.018, 6)
      expect(visorPoint(a, 1).distanceTo(shellPoint(a, edge.bottom))).toBeCloseTo(0.018, 6)
    }
  })
})
