/*
 * PROYECTO: MotoSOS
 * MATERIA: Sistemas Programables
 * INTEGRANTES:
 * Alan Mauricio Martínez Coronado — 23240005
 * Emmanuel Alejandro García Silva — 23240007
 * Cristobal Guerrero Fernandez — 23240014
 * OBJETIVO: Automatizar el procedimiento measure contrast del proyecto MotoSOS.
 */
import { readFile, writeFile, mkdir } from 'node:fs/promises'
const css = await readFile('src/styles/index.css', 'utf8')
function block(marker) {
  return css.slice(css.indexOf(marker)).split('}')[0]
}
function color(source, name) {
  const value = source.match(new RegExp(`--${name}:\\s*(#[\\da-f]+)`, 'i'))?.[1]
  if (!value) throw new Error(`Missing ${name}`)
  return value
}
function luminance(hex) {
  const channels = hex
    .slice(1)
    .match(/../g)
    .map((value) => parseInt(value, 16) / 255)
    .map((value) => (value <= 0.04045 ? value / 12.92 : ((value + 0.055) / 1.055) ** 2.4))
  return channels[0] * 0.2126 + channels[1] * 0.7152 + channels[2] * 0.0722
}
const results = []
for (const [theme, source] of [
  ['light', block(':root {')],
  ['dark', block('html:not(.light) {')],
])
  for (const token of ['empty', 'cyan']) {
    const foreground = color(source, token),
      background = color(source, 'surface'),
      a = luminance(foreground),
      b = luminance(background),
      ratio = (Math.max(a, b) + 0.05) / (Math.min(a, b) + 0.05)
    results.push({
      theme,
      token,
      foreground,
      background,
      ratio: Number(ratio.toFixed(2)),
      passes: ratio >= 4.5,
    })
  }
await mkdir('.tools/correcciones', { recursive: true })
await writeFile('.tools/correcciones/contrast-results.json', JSON.stringify(results, null, 2))
if (results.some((row) => !row.passes)) throw new Error('Informational text contrast below 4.5:1')
console.log(JSON.stringify(results))
