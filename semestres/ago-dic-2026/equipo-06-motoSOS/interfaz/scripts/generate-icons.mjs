/*
 * PROYECTO: MotoSOS
 * MATERIA: Sistemas Programables
 * INTEGRANTES:
 * Alan Mauricio Martínez Coronado — 23240005
 * Emmanuel Alejandro García Silva — 23240007
 * Cristobal Guerrero Fernandez — 23240014
 * OBJETIVO: Automatizar el procedimiento generate icons del proyecto MotoSOS.
 */
import { mkdirSync, writeFileSync } from 'node:fs'
import { join } from 'node:path'
import { deflateSync } from 'node:zlib'

function crc32(buffer) {
  let crc = 0xffffffff
  for (const byte of buffer) {
    crc ^= byte
    for (let bit = 0; bit < 8; bit += 1) crc = (crc >>> 1) ^ (0xedb88320 & -(crc & 1))
  }
  return (crc ^ 0xffffffff) >>> 0
}

function chunk(type, data) {
  const name = Buffer.from(type)
  const length = Buffer.alloc(4)
  length.writeUInt32BE(data.length)
  const checksum = Buffer.alloc(4)
  checksum.writeUInt32BE(crc32(Buffer.concat([name, data])))
  return Buffer.concat([length, name, data, checksum])
}

function render(size, maskable = false) {
  const pixels = Buffer.alloc(size * size * 4)
  const radius = maskable ? size / 2 : size * 0.22
  const insideRoundedRect = (x, y) => {
    const edge = Math.min(x, y, size - 1 - x, size - 1 - y)
    if (edge >= radius) return true
    const cx = x < radius ? radius : size - radius
    const cy = y < radius ? radius : size - radius
    return (x - cx) ** 2 + (y - cy) ** 2 <= radius ** 2
  }
  const fill = (x, y, [r, g, b, a = 255]) => {
    const offset = (y * size + x) * 4
    pixels[offset] = r
    pixels[offset + 1] = g
    pixels[offset + 2] = b
    pixels[offset + 3] = a
  }
  for (let y = 0; y < size; y += 1) {
    for (let x = 0; x < size; x += 1) {
      if (!insideRoundedRect(x, y) && !maskable) {
        fill(x, y, [0, 0, 0, 0])
        continue
      }
      fill(x, y, [8, 12, 18, 255])
      const nx = x / size
      const ny = y / size
      const helmet = ((nx - 0.49) / 0.3) ** 2 + ((ny - 0.47) / 0.31) ** 2 <= 1 && ny < 0.66
      const cutout = nx > 0.51 && ny > 0.47 && ny < 0.61
      const chin = nx > 0.27 && nx < 0.78 && ny > 0.59 && ny < 0.7
      const visor = nx > 0.47 && nx < 0.78 && ny > 0.39 && ny < 0.51
      if ((helmet && !cutout) || chin) fill(x, y, [32, 199, 217, 255])
      if (visor) fill(x, y, [220, 238, 244, 255])
      if ((nx - 0.68) ** 2 + (ny - 0.64) ** 2 < 0.012 ** 2) fill(x, y, [8, 12, 18, 255])
      if ((nx - 0.32) ** 2 + (ny - 0.39) ** 2 < 0.025 ** 2) fill(x, y, [246, 180, 75, 255])
    }
  }
  const raw = Buffer.alloc((size * 4 + 1) * size)
  for (let y = 0; y < size; y += 1) {
    raw[y * (size * 4 + 1)] = 0
    pixels.copy(raw, y * (size * 4 + 1) + 1, y * size * 4, (y + 1) * size * 4)
  }
  const header = Buffer.alloc(13)
  header.writeUInt32BE(size, 0)
  header.writeUInt32BE(size, 4)
  header[8] = 8
  header[9] = 6
  return Buffer.concat([
    Buffer.from([137, 80, 78, 71, 13, 10, 26, 10]),
    chunk('IHDR', header),
    chunk('IDAT', deflateSync(raw, { level: 9 })),
    chunk('IEND', Buffer.alloc(0)),
  ])
}

const output = join(process.cwd(), 'public', 'icons')
mkdirSync(output, { recursive: true })
writeFileSync(join(output, 'icon-192.png'), render(192))
writeFileSync(join(output, 'icon-512.png'), render(512))
writeFileSync(join(output, 'icon-maskable-512.png'), render(512, true))
console.log('MotoSOS PWA icons generated.')
