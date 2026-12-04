/*
 * PROYECTO: MotoSOS
 * MATERIA: Sistemas Programables
 * INTEGRANTES:
 * Alan Mauricio Martínez Coronado — 23240005
 * Emmanuel Alejandro García Silva — 23240007
 * Cristobal Guerrero Fernandez — 23240014
 * OBJETIVO: Implementar correcciones spec en Interfaz\tests\e2e.
 */
import { expect, test, type Page } from '@playwright/test'
import { mkdir, writeFile } from 'node:fs/promises'
const screenshots = 'docs/correcciones-auditoria/capturas'
async function login(page: Page, uid = 'qa-admin') {
  await page.goto('/login')
  await page.getByLabel('Correo electrónico', { exact: true }).fill(`${uid}@example.invalid`)
  await page.getByLabel('Contraseña', { exact: true }).fill('Demo-only-2026!')
  await page.getByRole('button', { name: 'Entrar al panel', exact: true }).click()
  await expect(page.getByRole('heading', { name: 'Estado del casco', exact: true })).toBeVisible({
    timeout: 15000,
  })
}
test.describe('correcciones integradas (emuladores demo)', () => {
  test.skip(
    () => process.env.MOTOSOS_E2E_DEMO !== 'true',
    'Requires an explicitly built demo bundle and seeded emulators',
  )
  test('emergencia persistente, GPS antiguo y evento inexistente', async ({ page }) => {
    await login(page)
    await expect(page.getByText('Última emergencia sin resolución registrada')).toBeVisible()
    await expect(page.getByText('ESP32 sin telemetría reciente', { exact: true })).toBeVisible()
    await page.goto('/ubicacion')
    await expect(page.getByText('Última posición conocida', { exact: true }).first()).toBeVisible()
    await expect(page.getByText('En tiempo real', { exact: true })).toHaveCount(0)
    await page.goto('/emergencias/qa-does-not-exist')
    await expect(page.getByText('Evento no disponible', { exact: true })).toBeVisible()
    await expect(page.getByRole('heading', { name: 'Detalle del incidente' })).toHaveCount(0)
  })
  test('filtro sin coincidencias conserva la siguiente página', async ({ page }) => {
    await login(page)
    await page.goto('/emergencias')
    await page.getByLabel('Con GPS', { exact: true }).check()
    await expect(page.getByText(/Filtros sobre 25 registros/)).toBeVisible()
    await expect(page.getByRole('button', { name: 'Cargar 25 registros anteriores' })).toBeVisible()
    await page.getByRole('button', { name: 'Cargar 25 registros anteriores' }).click()
    await expect(page.getByText(/Filtros sobre 50 registros/)).toBeVisible()
    await expect(
      page.getByText('Última ubicación', { exact: true }).filter({ visible: true }).first(),
    ).toBeVisible()
  })
  test('navegación limitada y menú móvil con foco y Escape', async ({ page }) => {
    await page.setViewportSize({ width: 390, height: 844 })
    await login(page, 'qa-limited')
    await expect(
      page
        .getByRole('navigation', { name: 'Navegación móvil' })
        .getByRole('link', { name: 'IA', exact: true }),
    ).toHaveCount(0)
    const menu = page.getByRole('button', { name: 'Abrir menú' })
    await menu.click()
    await expect(page.getByRole('dialog')).toBeVisible()
    await expect(page.getByRole('dialog').getByRole('link', { name: 'Usuarios' })).toHaveCount(0)
    await page.keyboard.press('Escape')
    await expect(page.getByRole('dialog')).not.toBeVisible()
    await expect(menu).toBeFocused()
    await page.goto('/inteligencia-artificial')
    await expect(page.getByRole('heading', { name: 'Estado del casco', exact: true })).toBeVisible()
    await expect(page.getByText(/no tiene permiso|No tienes permiso/).first()).toBeVisible()
  })
  test('ruta protegida offline abandona la carga y ofrece reintentar', async ({
    page,
    context,
  }) => {
    await login(page)
    await page.evaluate(async () => {
      await navigator.serviceWorker.ready
    })
    await page.reload()
    await expect(page.getByRole('heading', { name: 'Estado del casco', exact: true })).toBeVisible()
    await context.setOffline(true)
    await page.reload()
    await expect(
      page.getByRole('button', { name: /Reintentar|Renovar permisos/ }).first(),
    ).toBeVisible({ timeout: 15000 })
    await expect(page.getByText(/Sin conexión/).first()).toBeVisible()
    await mkdir(screenshots, { recursive: true })
    await page.screenshot({
      path: `${screenshots}/offline-${test.info().project.name}.png`,
      fullPage: true,
    })
    await context.setOffline(false)
  })
  test('WebGL perdido se recupera y el render se detiene en pausa y fuera del viewport', async ({
    page,
  }, info) => {
    test.skip(info.project.name !== 'chromium', 'Measure one desktop GPU context at a time')
    test.setTimeout(90000)
    await page.setViewportSize({ width: 1280, height: 500 })
    await page.addInitScript(() => {
      ;(window as any).qaDraws = 0
      let tick = -1,
        last = -2
      const raf = window.requestAnimationFrame
      window.requestAnimationFrame = (callback) =>
        raf.call(window, (time) => {
          tick = time
          callback(time)
        })
      for (const name of [
        'drawElements',
        'drawArrays',
        'drawElementsInstanced',
        'drawArraysInstanced',
      ] as const) {
        const original = WebGL2RenderingContext.prototype[name]
        ;(WebGL2RenderingContext.prototype as any)[name] = function (...args: any[]) {
          if (this.canvas.isConnected && last !== tick) {
            last = tick
            ;(window as any).qaDraws++
          }
          return (original as any).apply(this, args)
        }
      }
    })
    await login(page)
    const interior = page.getByRole('button', { name: 'Interior', exact: true })
    await interior.scrollIntoViewIfNeeded()
    await expect(interior).toBeVisible()
    const canvas = page.locator('canvas').first()
    await expect(canvas).toBeVisible()
    // Permitir el renderizado más lento de Chromium en GitHub Actions.
    await expect
      .poll(() => page.evaluate(() => (window as any).qaDraws), { timeout: 30000 })
      .toBeGreaterThan(10)
    await page.getByRole('button', { name: 'Pausar rotación' }).click()
    await page.waitForTimeout(1800)
    const paused = await page.evaluate(() => (window as any).qaDraws)
    await page.waitForTimeout(400)
    const pausedFrames = (await page.evaluate(() => (window as any).qaDraws)) - paused
    expect(pausedFrames).toBeLessThanOrEqual(2)
    await page.getByRole('button', { name: 'Activar rotación' }).click()
    await page.evaluate(() => window.scrollTo(0, 0))
    await page.waitForTimeout(600)
    const outside = await page.evaluate(() => (window as any).qaDraws)
    await page.waitForTimeout(400)
    const outsideFrames = (await page.evaluate(() => (window as any).qaDraws)) - outside
    expect(outsideFrames).toBe(0)
    await interior.scrollIntoViewIfNeeded()
    await interior.click()
    await expect(page.getByRole('button', { name: /ESP32/ }).first()).toBeVisible()
    await mkdir(screenshots, { recursive: true })
    await page
      .locator('.dashboard-helmet')
      .screenshot({ path: `${screenshots}/casco-interior.png` })
    expect(
      await canvas.evaluate((el: HTMLCanvasElement) => {
        const gl = el.getContext('webgl2'),
          extension = gl?.getExtension('WEBGL_lose_context')
        extension?.loseContext()
        return Boolean(extension)
      }),
    ).toBe(true)
    await expect(page.getByText(/Se perdió el contexto WebGL/)).toBeVisible()
    await page.screenshot({ path: `${screenshots}/webgl-perdido.png`, fullPage: true })
    await page.getByRole('button', { name: 'Reintentar vista 3D' }).click()
    await expect(page.getByRole('button', { name: 'Exterior', exact: true })).toBeVisible()
    await expect(page.getByText(/Se perdió el contexto WebGL/)).toHaveCount(0)
    await mkdir('.tools/correcciones', { recursive: true })
    await writeFile(
      '.tools/correcciones/webgl-results.json',
      JSON.stringify(
        {
          pausedFrames,
          outsideFrames,
          sampleMilliseconds: 400,
          contextLossFallback: true,
          recovered: true,
        },
        null,
        2,
      ),
    )
  })
  test('sin WebGL2 inicial conserva datos y ofrece reintentar', async ({ page }) => {
    await page.addInitScript(() => {
      const original = HTMLCanvasElement.prototype.getContext
      ;(HTMLCanvasElement.prototype as any).getContext = function (
        type: string,
        ...args: unknown[]
      ) {
        return type === 'webgl2' ? null : (original as any).call(this, type, ...args)
      }
    })
    await login(page)
    await expect(page.getByText(/Vista 3D no disponible en este dispositivo/)).toBeVisible()
    await expect(page.getByRole('button', { name: 'Reintentar vista 3D' })).toBeVisible()
    await expect(page.getByText('Última emergencia sin resolución registrada')).toBeVisible()
  })
  test('matriz responsive y capturas comparables en ambos temas', async ({ page }, info) => {
    test.skip(info.project.name !== 'chromium', 'Full six-width matrix runs once')
    test.setTimeout(180000)
    await mkdir(screenshots, { recursive: true })
    await login(page)
    const routes = [
      ['dashboard', '/dashboard', 'Estado del casco'],
      ['ubicacion', '/ubicacion', 'Ubicación del dispositivo'],
      ['emergencias', '/emergencias', 'Emergencias y simulacros'],
      ['inexistente', '/emergencias/qa-does-not-exist', 'Evento no disponible'],
      ['camara', '/camara', 'Cámara IP'],
      ['ia', '/inteligencia-artificial', 'Inteligencia artificial'],
      ['usuarios', '/admin/usuarios', 'Usuarios autorizados'],
      ['perfil', '/perfil', 'Mi perfil'],
      ['configuracion', '/configuracion', 'Configuración'],
    ]
    for (const theme of ['dark', 'light']) {
      await page.evaluate((theme) => {
        localStorage.setItem('motosos-theme', theme)
        window.dispatchEvent(new Event('motosos-theme-change'))
      }, theme)
      for (const width of [320, 375, 390, 768, 1024, 1440]) {
        await page.setViewportSize({ width, height: 900 })
        for (const [name, url, heading] of routes) {
          await page.goto(url)
          await expect(page.getByRole('heading', { name: heading, exact: true })).toBeVisible()
          await page.evaluate(() => document.fonts.ready)
          expect(
            await page.evaluate(() => document.documentElement.scrollWidth <= innerWidth + 1),
            `${theme} ${width} ${url}`,
          ).toBe(true)
          if (width === 320 || width === 1440)
            await page.screenshot({
              path: `${screenshots}/${width}-${theme}-${name}.png`,
              fullPage: true,
            })
        }
      }
    }
    await mkdir('.tools/correcciones', { recursive: true })
    await writeFile(
      '.tools/correcciones/responsive-results.json',
      JSON.stringify(
        {
          widths: [320, 375, 390, 768, 1024, 1440],
          themes: ['dark', 'light'],
          routes: routes.map((row) => row[1]),
          combinations: 108,
          horizontalOverflow: 0,
        },
        null,
        2,
      ),
    )
  })
})
