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
// Archivo: interfaz/Servidor/tests/test-telemetria-simulada.test.js

import test from "node:test";
import assert from "node:assert/strict";
import { VirtualTelemetry } from "../telemetria-simulada.js";
const base = { accion:"GIRAR_DERECHA",motor_izquierdo:35,motor_derecho:15,
  servo_abierto:false,bomba_encendida:false, simulacion:true, hardware:false, motivo:"comando_virtual",timestamp_ms:100000 };
function send(store, value=base, opts={}) {return store.accept(store.topic, Buffer.from(JSON.stringify(value)), opts);}
test("acepta telemetría válida solo de simulador",()=>{
 const s=new VirtualTelemetry("nautilus-01",{clock:()=>100000});
 assert.equal(send(s),true); assert.equal(s.snapshot(true).estado.motor_izquierdo,35);
});
test("rechaza topics de firmware y mensajes retenidos",()=>{
 const s=new VirtualTelemetry("nautilus-01",{clock:()=>100000});
 assert.equal(s.accept("nautilus/v1/nautilus-01/command/motor",Buffer.from(JSON.stringify(base))),false);
 assert.equal(send(s,base,{retain:true}),false);
});
test("rechaza payload físico, fuera de rango y anticuado",()=>{
 const s=new VirtualTelemetry("nautilus-01",{clock:()=>100000});
 assert.equal(send(s,{...base,hardware:true}),false);
 assert.equal(send(s,{...base,motor_izquierdo:101}),false);
 assert.equal(send(s,{...base,timestamp_ms:70000}),false);
 assert.equal(send(s,{...base,accion:"AVANZAR_SIMULADO",bomba_encendida:true}),false);
});
test("caducidad y desconexión ocultan el estado",()=>{
 let now=100000; const s=new VirtualTelemetry("nautilus-01",{clock:()=>now,freshnessMs:2500});
 send(s); now=103000; assert.equal(s.snapshot(true).actualizado,false);
 assert.equal(s.snapshot(true).estado,null); now=100500; assert.equal(s.snapshot(false).estado,null);
});
