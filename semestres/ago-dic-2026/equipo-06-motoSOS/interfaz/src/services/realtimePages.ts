/*
 * PROYECTO: MotoSOS
 * MATERIA: Sistemas Programables
 * INTEGRANTES:
 * Alan Mauricio Martínez Coronado — 23240005
 * Emmanuel Alejandro García Silva — 23240007
 * Cristobal Guerrero Fernandez — 23240014
 * OBJETIVO: Implementar la integración de datos realtime Pages de la interfaz.
 */
import type { Cursor } from '@/hooks/useRealtimeResource'

export type RealtimeNode = { key: string; value: unknown }
type Page = {
  cursor: Cursor | null
  nodes: RealtimeNode[]
  more: boolean
  ready: boolean
  active: boolean
  stop?: () => void
}

// Keep loaded pages live and rebuild following boundaries after head changes.
export function subscribeRealtimePages({
  pageSize,
  pageCount,
  subscribe,
  publish,
}: {
  pageSize: number
  pageCount: number
  subscribe: (cursor: Cursor | null, consume: (nodes: RealtimeNode[]) => void) => () => void
  publish: (result: { nodes: RealtimeNode[]; more: boolean; loading: boolean }) => void
}) {
  const pages: Page[] = []
  let disposed = false
  const truncate = (from: number) => {
    for (const page of pages.splice(from)) {
      page.active = false
      page.stop?.()
    }
  }
  const emit = () => {
    if (disposed) return
    const nodes = [
      ...new Map(pages.flatMap((page) => page.nodes).map((node) => [node.key, node])).values(),
    ]
    nodes.sort((a, b) => {
      const timestamp = (node: RealtimeNode) =>
        Number((node.value as Record<string, unknown>)?.timestamp ?? 0)
      return timestamp(a) - timestamp(b) || (a.key < b.key ? -1 : a.key > b.key ? 1 : 0)
    })
    publish({
      nodes,
      more: pages.at(-1)?.more ?? false,
      loading: pages.some((page) => !page.ready),
    })
  }
  const listen = (index: number, cursor: Cursor | null) => {
    const existing = pages[index]
    if (
      existing &&
      existing.cursor?.key === cursor?.key &&
      existing.cursor?.timestamp === cursor?.timestamp
    )
      return
    truncate(index)
    const page: Page = { cursor, nodes: [], more: false, ready: false, active: true }
    pages.push(page)
    emit()
    const stop = subscribe(cursor, (nodes) => {
      if (disposed || !page.active) return
      page.nodes = nodes.slice(-pageSize)
      page.more = nodes.length > pageSize
      page.ready = true
      const first = page.nodes[0]
      if (index + 1 < pageCount && page.more && first) {
        const timestamp = (first.value as Record<string, unknown>)?.timestamp
        listen(index + 1, {
          key: first.key,
          timestamp: typeof timestamp === 'number' ? timestamp : null,
        })
      } else truncate(index + 1)
      emit()
    })
    if (page.active) page.stop = stop
    else stop()
  }
  listen(0, null)
  return () => {
    disposed = true
    truncate(0)
  }
}
