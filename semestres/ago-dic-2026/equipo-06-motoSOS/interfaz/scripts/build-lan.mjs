/*
 * PROYECTO: MotoSOS
 * MATERIA: Sistemas Programables
 * INTEGRANTES:
 * Alan Mauricio Martínez Coronado — 23240005
 * Emmanuel Alejandro García Silva — 23240007
 * Cristobal Guerrero Fernandez — 23240014
 * OBJETIVO: Automatizar el procedimiento build lan del proyecto MotoSOS.
 */
import { spawnSync } from 'node:child_process'
import { writeFile } from 'node:fs/promises'
import { loadEnv } from 'vite'
const values = loadEnv('production', process.cwd(), 'VITE_')
if (values.VITE_USE_EMULATORS === 'true' || values.VITE_FIREBASE_PROJECT_ID?.startsWith('demo-'))
  throw new Error(
    'El build LAN usa Firebase configurado. Para datos ficticios utiliza build:demo y los emuladores.',
  )
const result = spawnSync(
  process.execPath,
  ['node_modules/vite/bin/vite.js', 'build', '--outDir', '.lan-dist'],
  {
    stdio: 'inherit',
    windowsHide: true,
    env: { ...process.env, VITE_ADMIN_API_URL: 'same-origin' },
  },
)
if (result.status !== 0) process.exitCode = result.status ?? 1
else
  await writeFile(
    '.lan-dist/lan-build.json',
    JSON.stringify(
      {
        target: 'lan',
        adminApi: 'same-origin',
        firebase: 'configured-cloud',
        builtAt: new Date().toISOString(),
      },
      null,
      2,
    ),
  )
