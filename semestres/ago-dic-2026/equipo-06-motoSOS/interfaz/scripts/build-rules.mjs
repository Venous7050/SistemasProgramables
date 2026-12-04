/*
 * PROYECTO: MotoSOS
 * MATERIA: Sistemas Programables
 * INTEGRANTES:
 * Alan Mauricio Martínez Coronado — 23240005
 * Emmanuel Alejandro García Silva — 23240007
 * Cristobal Guerrero Fernandez — 23240014
 * OBJETIVO: Automatizar el procedimiento build rules del proyecto MotoSOS.
 */
import { writeFile } from 'node:fs/promises'

const profile = "root.child('moto_sos/usuarios').child(auth.uid)"
const version = `((!${profile}.child('version_sesion').exists() && (auth.token.motosos_session_version === null || auth.token.motosos_session_version === 0)) || ${profile}.child('version_sesion').val() === auth.token.motosos_session_version)`
const active = `auth != null && auth.token.motosos_active === true && (auth.token.motosos_reader === true || auth.token.motosos_admin === true) && ${profile}.child('activo').val() === true && ${profile}.child('acceso_bloqueado').val() !== true && ${version}`
const admin = `(${active}) && auth.token.motosos_admin === true && ${profile}.child('rol').val() === 'admin'`
const permit = (name) =>
  `(${active}) && ((${admin}) || ${profile}.child('permisos/${name}').val() === true)`
const bounded = (permission, limit = 100) =>
  `(${permission}) && query.orderByChild === 'timestamp' && query.limitToLast != null && query.limitToLast <= ${limit}`
const readonly = (rule) => ({ '.read': rule, '.write': false })
const commandNames =
  "(newData.val() === 'buzzer' || newData.val() === 'vibrador' || newData.val() === 'ventilador' || newData.val() === 'cancelar')"
const commandValues = "(newData.val() === 'ON' || newData.val() === 'OFF')"
const commandRequest = {
  '.read': `(${permit('enviar_comandos')}) && auth.uid === $uid`,
  '.write': `(${permit('enviar_comandos')}) && auth.uid === $uid && !data.exists() && newData.exists() && $requestId.matches(/^[0-9a-fA-F-]{36}$/)`,
  '.validate': `newData.hasChildren(['timestamp', 'expira_en', 'comando', 'valor', 'estado']) && (newData.child('comando').val() !== 'cancelar' || (newData.child('valor').val() === 'ON' && root.child('moto_sos/telemetria_actual/estado_alerta').val() === 'ALERTA_PENDIENTE' && root.child('moto_sos/telemetria_actual/emergencia_confirmada').val() !== true && root.child('moto_sos/telemetria_actual/ultima_actualizacion').isNumber() && root.child('moto_sos/telemetria_actual/ultima_actualizacion').val() >= now - 15000 && root.child('moto_sos/telemetria_actual/ultima_actualizacion').val() <= now + 5000))`,
  timestamp: { '.validate': 'newData.isNumber() && newData.val() === now' },
  expira_en: {
    '.validate': 'newData.isNumber() && newData.val() > now && newData.val() <= now + 20000',
  },
  comando: { '.validate': commandNames },
  valor: { '.validate': commandValues },
  estado: { '.validate': "newData.val() === 'PENDIENTE'" },
  $other: { '.validate': false },
}
const collection = (permission) => ({
  ...readonly(bounded(permission)),
  '.indexOn': ['timestamp'],
  $id: readonly(permission),
})
const rules = {
  rules: {
    '.read': false,
    '.write': false,
    moto_sos: {
      telemetria_actual: readonly(admin),
      ubicacion_ultima_valida: readonly(admin),
      historico_accidentes: collection(admin),
      usuarios: { '.read': admin, $uid: { ...readonly('auth != null && auth.uid === $uid') } },
      auditoria: collection(admin),
      comandos: readonly(permit('enviar_comandos')),
      actuadores_estado: readonly(permit('enviar_comandos')),
      solicitudes_comando: {
        $uid: {
          ...readonly(
            `(${permit('enviar_comandos')}) && auth.uid === $uid && query.orderByChild === 'timestamp' && query.limitToLast != null && query.limitToLast <= 50`,
          ),
          '.indexOn': ['timestamp'],
          $requestId: commandRequest,
        },
      },
      vistas: {
        meta: readonly(active),
        telemetria: readonly(permit('ver_telemetria')),
        gps: readonly(permit('ver_ubicacion')),
        ultima_ubicacion: readonly(permit('ver_ubicacion')),
        emergencias: collection(permit('ver_emergencias')),
        ubicaciones_eventos: collection(permit('ver_ubicacion')),
        analisis: collection(permit('ver_ia')),
        fotografias: collection(permit('ver_camara')),
        ultima_fotografia: readonly(permit('ver_camara')),
        incidentes_activos: collection(permit('ver_emergencias')),
      },
      operaciones_administrativas: {
        ...readonly(bounded(admin, 50)),
        '.indexOn': ['timestamp'],
        $operationId: readonly(
          `(${active}) && ((${admin}) || data.child('actor_uid').val() === auth.uid)`,
        ),
      },
      admision_comandos: readonly(false),
      limites_funciones: readonly(false),
      resoluciones: readonly(false),
      configuracion: {
        ...readonly(admin),
        control_bridge: readonly(permit('enviar_comandos')),
        telemetry_bridge: readonly(
          `(${active}) && ((${admin}) || ${profile}.child('permisos/ver_ubicacion').val() === true || ${profile}.child('permisos/ver_telemetria').val() === true)`,
        ),
        servicios: readonly(active),
      },
    },
  },
}
await writeFile('database.rules.json', JSON.stringify(rules, null, 2) + '\n')
console.log('Local rules generated. Nothing deployed.')
