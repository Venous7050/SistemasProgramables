/*
 * PROYECTO: MotoSOS
 * MATERIA: Sistemas Programables
 * INTEGRANTES:
 * Alan Mauricio Martínez Coronado — 23240005
 * Emmanuel Alejandro García Silva — 23240007
 * Cristobal Guerrero Fernandez — 23240014
 * OBJETIVO: Verificar camera stream reader mediante pruebas automatizadas.
 */
import { describe, expect, it } from 'vitest'
import { readCameraStream } from '@/services/cameraStream'

const stream = (chunks: string[]) =>
  new Response(
    new ReadableStream({
      start(controller) {
        const encoder = new TextEncoder()
        for (const chunk of chunks) controller.enqueue(encoder.encode(chunk))
        controller.close()
      },
    }),
  )

describe('lector de video con memoria acotada', () => {
  it('respeta JSON fragmentado y descarta fotogramas atrasados del mismo lote', async () => {
    const frames: { sequence: number }[] = []
    await readCameraStream<{ sequence: number }>(
      stream(['{"seq', 'uence":1}\n{"sequence":2}\n', '{"sequence":3}\n']),
      (frame) => frames.push(frame),
    )
    expect(frames.map((frame) => frame.sequence)).toEqual([2, 3])
  })
  it('no acepta una revocación como un resultado de cámara', async () => {
    const frames: unknown[] = []
    await expect(
      readCameraStream(
        stream(['{"error":{"code":"permission-denied","message":"revocado"}}\n']),
        (frame) => frames.push(frame),
      ),
    ).rejects.toMatchObject({ status: 403 })
    expect(frames).toEqual([])
  })
  it('detecta el cierre con un JPEG/JSON incompleto', async () => {
    await expect(readCameraStream(stream(['{"jpeg":"incompleto']), () => {})).rejects.toThrow(
      'incompleto',
    )
  })
})
