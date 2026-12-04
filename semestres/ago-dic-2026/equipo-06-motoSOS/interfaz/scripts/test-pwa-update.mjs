/*
 * PROYECTO: MotoSOS
 * MATERIA: Sistemas Programables
 * INTEGRANTES:
 * Alan Mauricio Martínez Coronado — 23240005
 * Emmanuel Alejandro García Silva — 23240007
 * Cristobal Guerrero Fernandez — 23240014
 * OBJETIVO: Verificar pwa update mediante pruebas automatizadas.
 */
import { chromium } from '@playwright/test'
import { spawnSync } from 'node:child_process'
import { mkdir, writeFile, readFile } from 'node:fs/promises'
// Run after build:demo A and other E2E; preview must serve dist on port 4173.
const browser = await chromium.launch(),
  context = await browser.newContext(),
  page = await context.newPage()
try {
  await page.goto('http://127.0.0.1:4173/login')
  await page.evaluate(async () => {
    await navigator.serviceWorker.ready
  })
  await page.reload()
  await page.waitForFunction(() => Boolean(navigator.serviceWorker.controller))
  await page.getByLabel('Correo electrónico', { exact: true }).fill('unsaved@example.invalid')
  const initial = await page.evaluate(
    async () => (await navigator.serviceWorker.getRegistration())?.active?.scriptURL,
  )
  const build = spawnSync(process.execPath, ['scripts/build-demo.mjs'], {
    env: { ...process.env, VITE_BUILD_ID: 'demo-B' },
    encoding: 'utf8',
    windowsHide: true,
  })
  await mkdir('.tools/correcciones', { recursive: true })
  await writeFile('.tools/correcciones/pwa-build-B.log', build.stdout + build.stderr)
  if (build.status !== 0) throw new Error('Second PWA build failed')
  await page.evaluate(async () => {
    await (await navigator.serviceWorker.getRegistration())?.update()
  })
  const { expect } = await import('@playwright/test')
  await expect(page.getByText('Nueva versión disponible', { exact: true })).toBeVisible({
    timeout: 20000,
  })
  await expect(page.getByLabel('Correo electrónico', { exact: true })).toHaveValue(
    'unsaved@example.invalid',
  )
  await page.getByRole('button', { name: 'Posponer', exact: true }).click()
  await expect(page.getByText('Nueva versión disponible', { exact: true })).toHaveCount(0)
  await expect(page.getByLabel('Correo electrónico', { exact: true })).toHaveValue(
    'unsaved@example.invalid',
  )
  // Reopen the installed waiting-version notice after a navigation/reload.
  await page.reload()
  await expect(page.getByText('Nueva versión disponible', { exact: true })).toBeVisible({
    timeout: 20000,
  })
  await page.getByRole('button', { name: 'Actualizar aplicación', exact: true }).click()
  await expect(page.getByRole('heading', { name: 'Inicia sesión', exact: true })).toBeVisible()
  await page.waitForFunction(
    async () => !(await navigator.serviceWorker.getRegistration())?.waiting,
  )
  // Confirm build B actually loaded, not just a mocked update event.
  await page.getByLabel('Correo electrónico', { exact: true }).fill('qa-admin@example.invalid')
  await page.getByLabel('Contraseña', { exact: true }).fill('Demo-only-2026!')
  await page.getByRole('button', { name: 'Entrar al panel' }).click()
  await page.waitForURL('**/dashboard')
  await page.goto('http://127.0.0.1:4173/configuracion')
  await expect(page.getByText('Versión: demo-B', { exact: true })).toBeVisible()
  const keys = await page.evaluate(async () => {
    const found = []
    for (const key of await globalThis.caches.keys())
      for (const request of await (await globalThis.caches.open(key)).keys()) found.push(request.url)
    return found
  })
  if (keys.some((url) => /\/evidence\/|\/api\/|identitytoolkit|securetoken|firebaseio/.test(url)))
    throw new Error('Private resource unexpectedly cached')
  const sw = await readFile('dist/sw.js', 'utf8')
  if (/url:"assets\/(?:three-vendor|HelmetScene|charts-vendor)/.test(sw))
    throw new Error('Heavy chunks in essential precache')
  await mkdir('docs/correcciones-auditoria/capturas', { recursive: true })
  await page.screenshot({
    path: 'docs/correcciones-auditoria/capturas/pwa-build-B.png',
    fullPage: true,
  })
  await writeFile(
    '.tools/correcciones/pwa-results.json',
    JSON.stringify(
      {
        initialWorker: initial,
        buildA: 'demo-A',
        buildB: 'demo-B',
        actualWaitingWorker: true,
        postponePreservedForm: true,
        applied: true,
        privateCaches: 0,
        cacheEntries: keys.length,
      },
      null,
      2,
    ),
  )
  console.log(
    'Real A → B PWA update passed: waiting, postpone, apply, build B and private cache exclusion.',
  )
} finally {
  await context.close()
  await browser.close()
}
