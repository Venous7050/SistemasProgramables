/*
 * PROYECTO: MotoSOS
 * MATERIA: Sistemas Programables
 * INTEGRANTES:
 * Alan Mauricio Martínez Coronado — 23240005
 * Emmanuel Alejandro García Silva — 23240007
 * Cristobal Guerrero Fernandez — 23240014
 * OBJETIVO: Automatizar el procedimiento run demo checks del proyecto MotoSOS.
 */
import { spawn } from 'node:child_process'
import { demoWebEnvironment } from './demo-environment.mjs'
const env = { ...process.env, ...demoWebEnvironment, MOTOSOS_E2E_DEMO: 'true' }
const children = []
function background(args) {
  const child = spawn(process.execPath, args, { env, stdio: 'inherit', windowsHide: true })
  children.push(child)
  return child
}
function run(args) {
  return new Promise((resolve, reject) => {
    const child = background(args)
    child.on('error', reject)
    child.on('exit', (code) =>
      code === 0 ? resolve() : reject(new Error(`Failed: ${args.join(' ')} (${code})`)),
    )
  })
}
async function ready(url) {
  for (let i = 0; i < 50; i++) {
    try {
      await fetch(url)
      return
    } catch {
      await new Promise((resolve) => setTimeout(resolve, 200))
    }
  }
  throw new Error(`Local server unavailable: ${url}`)
}
try {
  await run(['node_modules/vitest/vitest.mjs', 'run'])
  await run(['scripts/measure-contrast.mjs'])
  await run(['scripts/seed-demo.mjs'])
  await run(['scripts/backfill-demo.mjs'])
  background(['server/start-demo.mjs'])
  await ready('http://127.0.0.1:15002/api/getServiceStatus')
  await run(['scripts/test-api-demo.mjs'])
  await run(['scripts/test-retention-demo.mjs'])
  await run(['scripts/build-demo.mjs'])
  background([
    'node_modules/vite/bin/vite.js',
    'preview',
    '--host',
    '127.0.0.1',
    '--port',
    '4173',
    '--strictPort',
  ])
  await ready('http://127.0.0.1:4173')
  await run(['node_modules/@playwright/test/cli.js', 'test', '--workers', '2'])
  await run(['scripts/test-pwa-update.mjs'])
} finally {
  for (const child of children) if (child.exitCode === null) child.kill('SIGTERM')
}
