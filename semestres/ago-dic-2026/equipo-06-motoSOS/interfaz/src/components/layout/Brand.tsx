/*
 * PROYECTO: MotoSOS
 * MATERIA: Sistemas Programables
 * INTEGRANTES:
 * Alan Mauricio Martínez Coronado — 23240005
 * Emmanuel Alejandro García Silva — 23240007
 * Cristobal Guerrero Fernandez — 23240014
 * OBJETIVO: Presentar y gestionar el componente de interfaz Brand.
 */
export function Brand({ compact = false }: { compact?: boolean }) {
  return (
    <div className="flex items-center gap-3">
      <img src="/icons/motosos.svg" alt="" className="h-10 w-10 rounded-xl" />
      {!compact && (
        <div>
          <div className="text-lg font-extrabold tracking-[-0.04em]">MotoSOS</div>
          <div className="muted text-[0.65rem] font-bold tracking-[0.14em] uppercase">
            Control web
          </div>
        </div>
      )}
    </div>
  )
}
