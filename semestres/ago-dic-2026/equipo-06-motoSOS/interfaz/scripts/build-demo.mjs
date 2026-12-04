/*
 * PROYECTO: MotoSOS
 * MATERIA: Sistemas Programables
 * INTEGRANTES:
 * Alan Mauricio Martínez Coronado — 23240005
 * Emmanuel Alejandro García Silva — 23240007
 * Cristobal Guerrero Fernandez — 23240014
 * OBJETIVO: Automatizar el procedimiento build demo del proyecto MotoSOS.
 */
import { spawnSync } from 'node:child_process'
import { demoWebEnvironment } from './demo-environment.mjs'
const result = spawnSync(
  process.execPath,
  ['node_modules/vite/bin/vite.js', 'build', ...process.argv.slice(2)],
  {
    stdio: 'inherit',
    windowsHide: true,
    env: {
      ...process.env,
      ...demoWebEnvironment,
      VITE_BUILD_ID: process.env.VITE_BUILD_ID || 'demo-A',
    },
  },
)
process.exitCode = result.status ?? 1
