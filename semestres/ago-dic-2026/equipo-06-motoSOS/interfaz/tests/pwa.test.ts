/*
 * PROYECTO: MotoSOS
 * MATERIA: Sistemas Programables
 * INTEGRANTES:
 * Alan Mauricio Martínez Coronado — 23240005
 * Emmanuel Alejandro García Silva — 23240007
 * Cristobal Guerrero Fernandez — 23240014
 * OBJETIVO: Verificar pwa mediante pruebas automatizadas.
 */
// @vitest-environment node
import { existsSync, readFileSync } from 'node:fs'
import { resolve } from 'node:path'
import { describe, expect, it } from 'vitest'

describe('PWA', () => {
  it('incluye iconos instalables de 192, 512 y maskable', () => {
    for (const name of ['icon-192.png', 'icon-512.png', 'icon-maskable-512.png']) {
      expect(existsSync(resolve('public/icons', name))).toBe(true)
    }
  })

  it('configura standalone y evita cachear Firebase como contenido estático', () => {
    const config = readFileSync(resolve('vite.config.ts'), 'utf8')
    expect(config).toContain("display: 'standalone'")
    expect(config).toContain("handler: 'NetworkOnly'")
    expect(config).toContain('firebaseio')
  })
})
