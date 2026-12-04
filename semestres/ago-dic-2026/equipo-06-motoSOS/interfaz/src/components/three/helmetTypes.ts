/*
 * PROYECTO: MotoSOS
 * MATERIA: Sistemas Programables
 * INTEGRANTES:
 * Alan Mauricio Martínez Coronado — 23240005
 * Emmanuel Alejandro García Silva — 23240007
 * Cristobal Guerrero Fernandez — 23240014
 * OBJETIVO: Presentar y gestionar el componente de interfaz helmet Types.
 */
import type { EmergencyState } from '@/types/domain'

export type HelmetView = 'exterior' | 'interior'

export type HelmetComponentId =
  'antenna' | 'buzzer' | 'vibrator' | 'max30102' | 'fan' | 'temperature' | 'gps' | 'esp32' | 'mpu'

export type HelmetComponentDefinition = {
  id: HelmetComponentId
  name: string
  shortName: string
  description: string
  position: [number, number, number]
  accent: string
}

export type HelmetComponentStatuses = Partial<Record<HelmetComponentId, string>>

export const HELMET_COMPONENTS: HelmetComponentDefinition[] = [
  {
    id: 'antenna',
    name: 'Antena GPS',
    shortName: 'Antena',
    description: 'Refuerza la recepción de la señal de ubicación.',
    position: [0, 0.86, -1.02],
    accent: '#d9dde2',
  },
  {
    id: 'buzzer',
    name: 'Buzzer',
    shortName: 'Buzzer',
    description: 'Emite la alerta sonora del sistema.',
    position: [-0.54, 0.48, 0.12],
    accent: '#f2b84b',
  },
  {
    id: 'vibrator',
    name: 'Vibrador',
    shortName: 'Vibrador',
    description: 'Genera una alerta háptica dentro del casco.',
    position: [0.54, 0.5, 0.12],
    accent: '#a7b1be',
  },
  {
    id: 'max30102',
    name: 'MAX30102',
    shortName: 'Pulso',
    description: 'Estima el pulso cardíaco de forma experimental.',
    position: [0.59, 0.06, 0.16],
    accent: '#ef476f',
  },
  {
    id: 'fan',
    name: 'Ventilador',
    shortName: 'Ventilador',
    description: 'Apoya la ventilación automática o remota.',
    position: [-0.6, 0.04, 0.16],
    accent: '#27c3d6',
  },
  {
    id: 'temperature',
    name: 'Sensor de temperatura',
    shortName: 'Temperatura',
    description: 'Mide la temperatura interna reportada por el casco.',
    position: [-0.5, -0.4, 0.26],
    accent: '#ff9f43',
  },
  {
    id: 'gps',
    name: 'Módulo GPS',
    shortName: 'GPS',
    description: 'Obtiene la ubicación disponible del motociclista.',
    position: [-0.14, -0.44, 0.43],
    accent: '#6ed8a7',
  },
  {
    id: 'esp32',
    name: 'ESP32',
    shortName: 'ESP32',
    description: 'Control principal y enlace de comunicaciones del sistema.',
    position: [0, -0.67, 0.46],
    accent: '#28a5d8',
  },
  {
    id: 'mpu',
    name: 'MPU / Giroscopio',
    shortName: 'MPU',
    description: 'Detecta aceleración, orientación e impactos.',
    position: [0.36, -0.43, 0.36],
    accent: '#a78bfa',
  },
]

export const HELMET_STATE_VISUALS: Record<
  EmergencyState,
  { accent: string; label: string; intensity: number; shell: string; muted: boolean }
> = {
  NORMAL: {
    accent: '#22d3c5',
    label: 'Operación normal',
    intensity: 0.08,
    shell: '#11161c',
    muted: false,
  },
  ALERTA_PENDIENTE: {
    accent: '#f6b84b',
    label: 'Alerta pendiente',
    intensity: 1.05,
    shell: '#181614',
    muted: false,
  },
  EMERGENCIA_CONFIRMADA: {
    accent: '#ff4d61',
    label: 'Emergencia confirmada',
    intensity: 2,
    shell: '#1b1316',
    muted: false,
  },
  FALSA_ALARMA: {
    accent: '#38c9da',
    label: 'Falsa alarma',
    intensity: 0.15,
    shell: '#12191d',
    muted: false,
  },
  DESCONECTADO: {
    accent: '#718096',
    label: 'Sin telemetría',
    intensity: 0.18,
    shell: '#1a1e23',
    muted: true,
  },
  DESCONOCIDO: {
    accent: '#8893a2',
    label: 'Estado no disponible',
    intensity: 0.3,
    shell: '#171c22',
    muted: true,
  },
}

export function getHelmetComponent(id: HelmetComponentId | null) {
  return HELMET_COMPONENTS.find((component) => component.id === id) ?? null
}
