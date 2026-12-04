/*
 * PROYECTO: MotoSOS
 * MATERIA: Sistemas Programables
 * INTEGRANTES:
 * Alan Mauricio Martínez Coronado — 23240005
 * Emmanuel Alejandro García Silva — 23240007
 * Cristobal Guerrero Fernandez — 23240014
 * OBJETIVO: Implementar el servicio local camera vision worker del gateway web.
 */
// One private Python worker per gateway/configuration, spawned only on demand.
import { spawn } from 'node:child_process'
import { resolve } from 'node:path'

export class CameraVisionWorker {
  constructor(bridge) {
    this.bridge = bridge
    this.pending = new Map()
    this.sequence = 0
    this.child = null
    this.buffer = ''
    this.fingerprint = ''
  }

  ensure(values) {
    const settings = Object.fromEntries(
      Object.entries(values).filter(([key]) =>
        /^(CAMERA_|YOLO_|OCR_|PLATE_MODEL_PATH$|MOTOSOS_(CAMERA_|YOLO_))/.test(key),
      ),
    )
    const fingerprint = JSON.stringify(settings)
    if (this.child && fingerprint === this.fingerprint) return
    this.close()
    this.fingerprint = fingerprint
    const executable =
      values.MOTOSOS_PYTHON ||
      resolve(
        this.bridge,
        '.venv',
        process.platform === 'win32' ? 'Scripts/python.exe' : 'bin/python',
      )
    const child = spawn(executable, ['-u', '-m', 'servidor.camera_worker'], {
      cwd: this.bridge,
      env: { ...process.env, ...settings, PYTHONIOENCODING: 'utf-8' },
      windowsHide: true,
      stdio: ['pipe', 'pipe', 'pipe'],
    })
    this.child = child
    this.buffer = ''
    child.stdout.setEncoding('utf8')
    child.stdout.on('data', (chunk) => {
      this.buffer += chunk
      if (this.buffer.length > 32_000_000) {
        this.close()
        return
      }
      let newline
      while ((newline = this.buffer.indexOf('\n')) !== -1) {
        const line = this.buffer.slice(0, newline)
        this.buffer = this.buffer.slice(newline + 1)
        try {
          const message = JSON.parse(line)
          const waiting = this.pending.get(message.id)
          if (!waiting) continue
          this.pending.delete(message.id)
          clearTimeout(waiting.timer)
          if (message.error) {
            console.error('Motor de camara:', message.error)
            waiting.reject(new Error('La cámara o el análisis no pudieron completar la operación.'))
          } else waiting.resolve(message.result)
        } catch (error) {
          console.error('Protocolo de camara:', error.name)
          this.close()
          return
        }
      }
    })
    // Drain stderr without storing frames, URLs, OCR or secrets in gateway logs.
    child.stderr.on('data', () => {})
    const ended = () => {
      if (this.child !== child) return
      this.child = null
      this.rejectPending()
    }
    child.on('error', ended)
    child.on('exit', ended)
    child.stdin.on('error', ended)
  }

  rejectPending() {
    for (const waiting of this.pending.values()) {
      clearTimeout(waiting.timer)
      waiting.reject(new Error('El motor de cámara no está disponible.'))
    }
    this.pending.clear()
  }

  request(action, values) {
    clearTimeout(this.idle)
    this.ensure(values)
    const id = ++this.sequence
    return new Promise((resolve, reject) => {
      const timer = setTimeout(
        () => {
          this.pending.delete(id)
          reject(
            new Error(
              action === 'capture'
                ? 'La captura o su análisis excedieron el tiempo límite.'
                : 'El motor de cámara no respondió.',
            ),
          )
        },
        action === 'capture' ? 120000 : action === 'prepare' ? 30000 : 15000,
      )
      timer.unref?.()
      this.pending.set(id, { resolve, reject, timer })
      this.child.stdin.write(JSON.stringify({ id, action }) + '\n')
    })
  }

  async release(values) {
    if (!this.child) return
    await this.request('stop', values).catch(() => {})
    this.retire()
  }

  retire() {
    clearTimeout(this.idle)
    this.idle = setTimeout(() => {
      if (this.pending.size) this.retire()
      else this.close()
    }, 30000)
    this.idle.unref?.()
  }

  close() {
    clearTimeout(this.idle)
    const child = this.child
    this.child = null
    this.rejectPending()
    if (child) {
      child.stdin.end()
      const timer = setTimeout(() => child.kill(), 7000)
      timer.unref?.()
      child.once('exit', () => clearTimeout(timer))
    }
  }
}
