/*
 * PROYECTO: MotoSOS
 * MATERIA: Sistemas Programables
 * INTEGRANTES:
 * Alan Mauricio Martínez Coronado — 23240005
 * Emmanuel Alejandro García Silva — 23240007
 * Cristobal Guerrero Fernandez — 23240014
 * OBJETIVO: Implementar navigation en Interfaz\src\config.
 */
import {
  Bot,
  Camera,
  ClipboardList,
  Gauge,
  History,
  MapPinned,
  Settings,
  SlidersHorizontal,
  UserRound,
  UsersRound,
} from 'lucide-react'
import type { Permission } from '../../shared/contracts'
export const navigation = [
  { id: 'dashboard', to: '/dashboard', label: 'Dashboard', bottom: 'Inicio', icon: Gauge },
  {
    id: 'location',
    to: '/ubicacion',
    label: 'Ubicación',
    bottom: 'Mapa',
    icon: MapPinned,
    permission: 'ver_ubicacion',
  },
  {
    id: 'emergencies',
    to: '/emergencias',
    label: 'Emergencias',
    bottom: 'Eventos',
    icon: History,
    permission: 'ver_emergencias',
  },
  { id: 'camera', to: '/camara', label: 'Cámara', icon: Camera, permission: 'ver_camara' },
  {
    id: 'ai',
    to: '/inteligencia-artificial',
    label: 'Inteligencia artificial',
    bottom: 'IA',
    icon: Bot,
    permission: 'ver_ia',
  },
  {
    id: 'controls',
    to: '/controles',
    label: 'Controles',
    icon: SlidersHorizontal,
    permission: 'enviar_comandos',
  },
  { id: 'users', to: '/admin/usuarios', label: 'Usuarios', icon: UsersRound, admin: true },
  { id: 'audit', to: '/admin/auditoria', label: 'Auditoría', icon: ClipboardList, admin: true },
  { id: 'settings', to: '/configuracion', label: 'Configuración', icon: Settings, admin: true },
  { id: 'profile', to: '/perfil', label: 'Mi perfil', icon: UserRound },
] satisfies {
  id: string
  to: string
  label: string
  bottom?: string
  icon: typeof Gauge
  permission?: Permission
  admin?: boolean
}[]
export function visibleNavigation(admin: boolean, can: (permission: Permission) => boolean) {
  return navigation.filter(
    (item) =>
      (!('admin' in item) || !item.admin || admin) &&
      (!('permission' in item) || !item.permission || can(item.permission)),
  )
}
