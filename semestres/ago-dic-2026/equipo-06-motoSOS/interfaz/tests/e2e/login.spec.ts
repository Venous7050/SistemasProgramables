/*
 * PROYECTO: MotoSOS
 * MATERIA: Sistemas Programables
 * INTEGRANTES:
 * Alan Mauricio Martínez Coronado — 23240005
 * Emmanuel Alejandro García Silva — 23240007
 * Cristobal Guerrero Fernandez — 23240014
 * OBJETIVO: Implementar login spec en Interfaz\tests\e2e.
 */
import { expect, test } from '@playwright/test'
import { mkdir } from 'node:fs/promises'

test('login responsive sin registro público', async ({ page }) => {
  await page.goto('/login')
  await expect(page.getByRole('heading', { name: 'Inicia sesión' })).toBeVisible()
  await expect(page.getByText(/No existe registro público/i)).toBeVisible()
  await expect(page.getByLabel('Correo electrónico')).toBeVisible()
  await expect(page.getByRole('textbox', { name: 'Contraseña', exact: true })).toBeVisible()
  await mkdir('docs/correcciones-auditoria/capturas', { recursive: true })
  await page.screenshot({
    path: `docs/correcciones-auditoria/capturas/login-dark-${test.info().project.name}.png`,
    fullPage: true,
  })
  await page.getByRole('button', { name: 'Activar modo claro' }).click()
  await page.screenshot({
    path: `docs/correcciones-auditoria/capturas/login-light-${test.info().project.name}.png`,
    fullPage: true,
  })
})

test('manifest instalable disponible', async ({ request }) => {
  const manifest = await request.get('/manifest.webmanifest')
  expect(manifest.ok()).toBeTruthy()
  const body = await manifest.json()
  expect(body.display).toBe('standalone')
  expect(body.icons).toEqual(
    expect.arrayContaining([
      expect.objectContaining({ sizes: '192x192' }),
      expect.objectContaining({ sizes: '512x512' }),
    ]),
  )
})
