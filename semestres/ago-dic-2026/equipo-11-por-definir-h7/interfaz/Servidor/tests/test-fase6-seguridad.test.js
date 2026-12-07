// NAUTILUS-V6 | ENCABEZADO ACADEMICO
// Institucion: Tecnologico Nacional de Mexico, Campus Leon
// Materia: Sistemas Programables
// Periodo: Agosto - Diciembre 2026
// Proyecto: NAUTILUS-V6
// Equipo: 11
// Integrantes:
//   Gonzalez Valderrama Carla Navil
//   Torres Juarez Fabian
//   Campos Govea Johan Yohed
// Archivo: interfaz/Servidor/tests/test-fase6-seguridad.test.js

// Fase 6: pruebas deterministas del canal de telemetria, sin MQTT real.
import test from 'node:test';
import assert from 'node:assert/strict';
import {VirtualTelemetry} from '../telemetria-simulada.js';

const make = (ts, extra = {}) => ({
  accion: 'AVANZAR_SIMULADO', motor_izquierdo: 30, motor_derecho: 30,
  servo_abierto: false, bomba_encendida: false,
  simulacion: true, hardware: false, motivo: 'comando_virtual', timestamp_ms: ts,
  ...extra
});
const send = (store, data, opts={}) => store.accept(store.topic, Buffer.from(JSON.stringify(data)), opts);

test('caduca tras 2.5 segundos sin reportes', () => {
  let now = 100000;
  const s = new VirtualTelemetry('nautilus-01', {clock:()=>now, freshnessMs:2500});
  assert.equal(send(s,make(now)),true);
  assert.equal(s.snapshot(true).actualizado,true);
  now += 2501;
  assert.equal(s.snapshot(true).actualizado,false);
  assert.equal(s.snapshot(true).estado,null);
});

test('desconexion MQTT oculta inmediatamente el estado', () => {
  const s = new VirtualTelemetry('nautilus-01',{clock:()=>100000});
  send(s,make(100000));
  assert.equal(s.snapshot(false).estado,null);
});

test('un mensaje invalido no reemplaza la telemetria valida', () => {
  const s = new VirtualTelemetry('nautilus-01',{clock:()=>100000});
  assert.equal(send(s,make(100000)),true);
  assert.equal(send(s,make(100000,{hardware:true})),false);
  assert.equal(s.snapshot(true).estado.accion,'AVANZAR_SIMULADO');
});

test('recoleccion virtual exige motor detenido', () => {
  const s = new VirtualTelemetry('nautilus-01',{clock:()=>100000});
  assert.equal(send(s,make(100000,{accion:'RECOLECTAR_SIMULADO',motor_izquierdo:0,motor_derecho:0,servo_abierto:true,bomba_encendida:true})),true);
  assert.equal(send(s,make(100000,{accion:'RECOLECTAR_SIMULADO',motor_izquierdo:30,motor_derecho:0,servo_abierto:true,bomba_encendida:true})),false);
});

test('rechaza topics del firmware y mensajes retenidos', () => {
  const s = new VirtualTelemetry('nautilus-01',{clock:()=>100000});
  assert.equal(s.accept('nautilus/v1/nautilus-01/command/motor',Buffer.from(JSON.stringify(make(100000)))),false);
  assert.equal(send(s,make(100000),{retain:true}),false);
});
