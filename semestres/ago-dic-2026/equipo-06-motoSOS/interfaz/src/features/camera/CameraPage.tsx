/*
 * PROYECTO: MotoSOS
 * MATERIA: Sistemas Programables
 * INTEGRANTES:
 * Alan Mauricio Martínez Coronado — 23240005
 * Emmanuel Alejandro García Silva — 23240007
 * Cristobal Guerrero Fernandez — 23240014
 * OBJETIVO: Presentar y gestionar el componente de interfaz Camera Page.
 */
import { Camera, ImageOff, LockKeyhole, Pause, Play, RefreshCw } from 'lucide-react'
import { Card } from '@/components/ui/Card'
import { PageHeader } from '@/components/ui/PageHeader'
import { StatusBadge } from '@/components/ui/StatusBadge'
import { FeedbackBanner } from '@/components/ui/FeedbackBanner'
import { useRealtimeResource } from '@/hooks/useRealtimeResource'
import { useEvidenceObjectUrl } from '@/hooks/useEvidenceObjectUrl'
import { useCameraCapabilities, type CameraState } from '@/hooks/useCameraCapabilities'
import { emergencyEventSchema } from '@/types/domain'
import { formatDateTime } from '@/utils/format'

const cameraLabels: Record<CameraState, string> = {
  unconfigured: 'Sin gateway configurado',
  unavailable: 'Cámara del teléfono no disponible',
  forbidden: 'Acceso denegado',
  disconnected: 'Sin imagen de la cámara del teléfono',
  paused: 'Visualización detenida',
  image: 'Conectada · Visualización activa',
  streaming: 'Conectando con IP Webcam',
}

export function CameraPage() {
  const camera = useCameraCapabilities(),
    source = useRealtimeResource('lastPhoto')
  const parsed = source.value ? emergencyEventSchema.safeParse(source.value) : null
  const latest = parsed?.success ? parsed.data : null
  const activePhotoId = camera.lastCapture?.id ?? latest?.id
  const hasSavedPhoto =
    Boolean(camera.lastCapture?.id) ||
    latest?.foto_storage?.estado === 'GUARDADO' ||
    Boolean(latest?.foto_local)
  const hasAnnotated = latest?.id === activePhotoId && Boolean(latest?.foto_anotada_local)
  const evidence = useEvidenceObjectUrl(
    hasAnnotated ? `${activePhotoId}_analizada` : activePhotoId,
    hasSavedPhoto,
  )
  const savedAnalysis = camera.lastCapture?.analysis ?? latest?.analisis_ia
  const lastCaptureTimestamp = camera.lastCapture?.timestamp ?? latest?.timestamp

  return (
    <div className="page">
      <PageHeader
        eyebrow="Evidencia visual y monitoreo manual"
        title="Cámara IP"
        description="Inicia la visualización para analizar el video automáticamente con YOLO y capturar fotografías bajo demanda."
      />
      <Card className="card-pad mb-4">
        <p className="text-sm leading-6">
          <strong>Nota operativa (IP Webcam):</strong> La transmisión de video en la aplicación IP
          Webcam del teléfono no puede encenderse remotamente si la app está cerrada; debes pulsar{' '}
          <em>Iniciar servidor</em> manualmente en el teléfono dentro de la misma red Wi-Fi antes de
          iniciar la visualización.
        </p>
      </Card>
      <div className="grid gap-4 lg:grid-cols-[1.35fr_.65fr]">
        <Card className="overflow-hidden">
          <div className="card-pad flex flex-wrap items-center justify-between gap-3 border-b border-[var(--line)]">
            <div>
              <p className="eyebrow">Acceso autenticado</p>
              <h2 className="mt-1 text-lg font-semibold">Cámara del casco (en tiempo real)</h2>
            </div>
            <StatusBadge
              label={
                camera.livePreview && camera.image
                  ? 'Vista en vivo activa'
                  : cameraLabels[camera.state]
              }
              tone={
                camera.state === 'image'
                  ? 'ok'
                  : camera.state === 'paused'
                    ? 'info'
                    : camera.state === 'disconnected' || camera.state === 'unavailable'
                      ? 'warning'
                      : 'neutral'
              }
            />
          </div>
          <div className="card-pad flex flex-wrap items-center gap-2 border-b border-[var(--line)]">
            <button
              type="button"
              className="button button-primary"
              disabled={!camera.paused && (camera.state === 'image' || camera.loading)}
              onClick={camera.startViewing}
            >
              <Play size={16} />
              Iniciar visualización
            </button>
            <button
              type="button"
              className="button button-secondary"
              disabled={camera.paused}
              onClick={camera.stopViewing}
            >
              <Pause size={16} />
              Detener visualización
            </button>
            <button
              type="button"
              className="button button-secondary"
              disabled={camera.capturing || camera.state === 'forbidden'}
              onClick={() => void camera.capturePhoto()}
            >
              <Camera size={16} />
              {camera.capturing ? 'Capturando…' : 'Capturar fotografía'}
            </button>
            <button
              type="button"
              className="button button-secondary"
              disabled={camera.loading}
              onClick={camera.retry}
            >
              <RefreshCw size={16} />
              {camera.loading ? 'Conectando…' : 'Reconectar visualización'}
            </button>
          </div>
          {camera.captureError && (
            <div className="px-6 pt-4">
              <p role="alert" className="text-sm text-[var(--red)]">
                {camera.captureError}
              </p>
            </div>
          )}
          {camera.error && (
            <div className="px-6 pt-4">
              <FeedbackBanner message={camera.error} />
            </div>
          )}
          <div className="card-pad grid grid-cols-2 gap-3 border-b border-[var(--line)] text-sm lg:grid-cols-4">
            <div>
              <p className="muted">Cámara</p>
              <strong>
                {camera.analysis?.connected
                  ? 'Conectada'
                  : camera.paused
                    ? 'Detenida'
                    : 'Sin imagen actual'}
              </strong>
            </div>
            <div>
              <p className="muted">YOLO</p>
              <strong>
                {camera.analysis?.yolo === 'ACTIVO'
                  ? 'Activo'
                  : camera.analysis?.yolo === 'ERROR'
                    ? 'Error del modelo'
                    : camera.analysis?.yolo === 'CARGANDO'
                      ? 'Cargando modelo'
                      : 'Inactivo'}
              </strong>
            </div>
            <div>
              <p className="muted">FPS de video mostrados</p>
              <strong data-testid="video-fps">{camera.videoFps?.toFixed(1) ?? '—'} FPS</strong>
            </div>
            <div>
              <p className="muted">FPS de inferencia YOLO</p>
              <strong>{camera.analysis?.analysisFps?.toFixed(1) ?? '—'} FPS</strong>
            </div>
            <div>
              <p className="muted">Objetos del último análisis</p>
              <strong>
                {camera.analysis?.connected &&
                camera.analysis?.analysisAt &&
                camera.analysis.analysisFresh !== false
                  ? camera.analysis.objectCount
                  : '—'}
              </strong>
            </div>
            <div className="col-span-2 lg:col-span-4">
              <p className="muted">
                Última detección:{' '}
                {camera.analysis?.lastDetectionAt
                  ? formatDateTime(camera.analysis.lastDetectionAt)
                  : 'Sin detecciones en esta sesión'}
              </p>
            </div>
          </div>
          {camera.lastCapture && !camera.captureError && (
            <div className="px-6 pt-4">
              <p role="status" className="text-sm text-[var(--cyan)]">
                Fotografía capturada y almacenada correctamente (
                {formatDateTime(camera.lastCapture.timestamp)}).
              </p>
            </div>
          )}
          <div className="flex min-h-[340px] flex-col items-center justify-center gap-4 p-6 text-center">
            {camera.image ? (
              <img
                src={camera.image}
                alt="Vista en tiempo real de la cámara del casco"
                className="max-h-96 w-full rounded-lg object-contain"
                data-frame-sequence={camera.frameIdentity?.sequence}
                data-frame-at={camera.frameIdentity?.frameAt}
                onLoad={(event) =>
                  camera.frameRendered(
                    Number(event.currentTarget.dataset.frameSequence),
                    Number(event.currentTarget.dataset.frameAt),
                  )
                }
              />
            ) : (
              <>
                <Camera size={38} className="muted" />
                <h3 className="text-lg font-semibold">{cameraLabels[camera.state]}</h3>
                <p className="muted max-w-lg text-sm leading-6">
                  {camera.state === 'paused'
                    ? 'La visualización en tiempo real está detenida. Pulsa "Iniciar visualización" cuando desees consultar la cámara.'
                    : camera.state === 'unconfigured'
                      ? 'La visualización requiere el gateway local o LAN autenticado.'
                      : camera.state === 'forbidden'
                        ? 'Tu cuenta no cuenta con el permiso ver_camara o la sesión requiere volver a autenticarse.'
                        : 'No hay una imagen actual del teléfono. Revisa la vista previa y los permisos de IP Webcam antes de volver a iniciar la visualización.'}
                </p>
              </>
            )}
            <div className="muted flex flex-wrap items-center justify-center gap-4 text-xs">
              {camera.checkedAt && (
                <span>Última comprobación: {formatDateTime(camera.checkedAt)}</span>
              )}
              {lastCaptureTimestamp && (
                <span>Última captura: {formatDateTime(lastCaptureTimestamp)}</span>
              )}
            </div>
            {camera.livePreview && camera.image && (
              <p className="muted text-xs">
                Video del último fotograma recibido. El resultado YOLO se muestra abajo sobre su
                propio fotograma; las matrículas se analizan al guardar una captura o un incidente.
              </p>
            )}
          </div>
          {camera.analysisImage && camera.analysis?.analysisFresh && (
            <figure className="border-t border-[var(--line)] p-4">
              <figcaption className="mb-2 text-sm">
                <strong>Último fotograma analizado por YOLO</strong>
                <p className="muted text-xs">
                  Fotograma #{camera.analysis.analysisSequence} ·{' '}
                  {formatDateTime(camera.analysis.analysisAt)} · Inferencia:{' '}
                  {camera.analysis.inferenceMs?.toFixed(0) ?? '—'} ms · Antigüedad:{' '}
                  {camera.analysis.analysisAgeMs ?? '—'} ms. Las cajas y la confianza corresponden a
                  esta imagen.
                </p>
              </figcaption>
              <img
                src={camera.analysisImage}
                alt="Fotograma analizado con recuadros, etiquetas y confianza YOLO"
                className="max-h-64 w-full rounded-lg object-contain"
              />
            </figure>
          )}
          <details className="border-t border-[var(--line)] p-4 text-sm" open>
            <summary className="cursor-pointer font-semibold">Diagnóstico de video en vivo</summary>
            <div className="muted mt-3 grid gap-2 sm:grid-cols-2">
              <p>
                Tiempo entre imágenes mostradas:{' '}
                <strong>{camera.frameIntervalMs?.toFixed(1) ?? '—'} ms</strong>
              </p>
              <p>
                FPS recibidos por OpenCV:{' '}
                <strong>{camera.analysis?.sourceFps?.toFixed(1) ?? '—'}</strong>
              </p>
              <p>
                Última inferencia terminada: {formatDateTime(camera.analysis?.analysisFinishedAt)}
              </p>
              <p>Antigüedad del fotograma al enviarlo: {camera.analysis?.frameAgeMs ?? '—'} ms</p>
            </div>
            <p className="muted mt-2 text-xs">
              Los FPS de video cuentan imágenes cargadas por el navegador, sin repetir números de
              fotograma. OpenCV y YOLO se miden por separado en ventanas de 3 segundos.
            </p>
            <ol
              className="muted mt-3 space-y-1 break-words text-xs"
              aria-label="Últimos tres fotogramas mostrados"
            >
              {camera.frameSamples.map((frame) => (
                <li key={frame.sequence}>
                  #{frame.sequence} · Recepción: {new Date(frame.frameAt).toISOString()} · Mostrado:{' '}
                  {new Date(frame.displayedAt).toISOString()} · Intervalo:{' '}
                  {frame.intervalMs?.toFixed(1) ?? '—'} ms
                </li>
              ))}
            </ol>
          </details>
        </Card>
        <Card className="card-pad">
          <div className="flex items-center gap-3">
            <LockKeyhole className="text-[var(--cyan)]" />
            <div>
              <p className="eyebrow">Última captura registrada</p>
              <h2 className="font-semibold">Evidencia privada</h2>
            </div>
          </div>
          {source.error && !latest && !camera.lastCapture && (
            <div className="mt-4">
              <FeedbackBanner message={source.error} onRetry={source.retry} />
            </div>
          )}
          <div className="mt-4 overflow-hidden rounded-xl bg-[var(--surface-2)]">
            {evidence.loading || source.loading ? (
              <div className="skeleton h-56" />
            ) : evidence.url ? (
              <img
                src={evidence.url}
                alt="Última evidencia autorizada"
                className="h-56 w-full object-cover"
              />
            ) : (
              <div className="flex h-56 flex-col items-center justify-center gap-3 p-5 text-center">
                <ImageOff className="muted" />
                <p className="muted text-sm">
                  {evidence.error || 'No hay una captura segura disponible para esta sesión.'}
                </p>
              </div>
            )}
          </div>
          <div className="mt-4 space-y-1 text-sm">
            {savedAnalysis && (
              <div className="mb-3">
                <p className="font-semibold">Análisis de la captura: {savedAnalysis.estado}</p>
                {savedAnalysis.objetos?.slice(0, 12).map((object, index) => (
                  <p className="muted" key={index}>
                    {object.descripcion} · {Math.round((object.confianza ?? 0) * 100)} %
                  </p>
                ))}
                {Boolean(savedAnalysis.placas_candidatas?.length) && (
                  <p className="muted">
                    Matrículas candidatas, requieren revisión:{' '}
                    {savedAnalysis.placas_candidatas?.map((plate) => plate.texto).join(', ')}
                  </p>
                )}
              </div>
            )}
            <p className="muted">
              <strong>Fecha y hora de la última captura:</strong>{' '}
              {lastCaptureTimestamp
                ? formatDateTime(lastCaptureTimestamp)
                : 'Sin capturas registradas'}
            </p>
            {(camera.lastCapture?.id || latest?.id) && (
              <p className="muted text-xs">
                Origen:{' '}
                {camera.lastCapture
                  ? 'Captura manual bajo demanda'
                  : latest?.tipo === 'CAPTURA_MANUAL'
                    ? 'Captura manual bajo demanda'
                    : 'Evidencia automática de incidente'}
              </p>
            )}
          </div>
        </Card>
      </div>
    </div>
  )
}
