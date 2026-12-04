/*
 * PROYECTO: MotoSOS
 * MATERIA: Sistemas Programables
 * INTEGRANTES:
 * Alan Mauricio Martínez Coronado — 23240005
 * Emmanuel Alejandro García Silva — 23240007
 * Cristobal Guerrero Fernandez — 23240014
 * OBJETIVO: Delegar el arranque local al coordinador Python del servidor.
 */
// Compatibilidad: delegar siempre al coordinador de los BAT para evitar duplicados.
import { spawnSync } from 'node:child_process'
import { existsSync } from 'node:fs'
import { dirname, resolve } from 'node:path'
import { fileURLToPath } from 'node:url'
const root = resolve(dirname(fileURLToPath(import.meta.url)), '..')
const bridge = resolve(process.env.MOTOSOS_BRIDGE_PATH || resolve(root, '../servidor'))
const python = resolve(
  bridge,
  process.platform === 'win32' ? '.venv/Scripts/python.exe' : '.venv/bin/python',
)
if (!existsSync(python)) throw new Error('No se encontro el entorno virtual del Bridge.')
for (const action of process.argv.includes('--bridge-only')
  ? ['start-bridge']
  : ['start-bridge', 'start-web']) {
  const result = spawnSync(python, ['-u', '-m', 'servidor.arranque', action], {
    cwd: bridge,
    stdio: 'inherit',
    windowsHide: true,
  })
  if (result.status) process.exit(result.status)
}
