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
// Archivo: interfaz/Servidor/tests/control-bridge.test.js

import test from "node:test";
import assert from "node:assert/strict";
import { ControlBridge } from "../control-bridge.js";
import { Telemetry } from "../telemetry.js";

function fixture(independent = true) {
  let now = 10000;
  const sent = [], replies = [];
  const state = { modo: "esp32", conectado: true, dispositivoConectado: true, recibidoEn: now,
    actuadores: { disponible: true, izquierdoPct: 0, derechoPct: 0, bombaDisponible: true, bombaEncendida: false,
      servoDisponible: true, servoObjetivoDeg: null, servoPwmActivo: false, servoCalibrado: false } };
  const bridge = new ControlBridge({ independent, now: () => now, getSnapshot: () => state,
    publish: (actuator, payload, done) => { sent.push({ actuator, payload }); done(null); },
    notify: (client, message) => replies.push({ client, ...message }) });
  const a = { id: "a", allowed: true }, b = { id: "b", allowed: true };
  let seq = 0;
  const command = (action, data = {}, client = a) => bridge.handle(client, { type: "control", requestId: "r-" + ++seq, action, ...data });
  const ack = (command, result = "applied", extra = {}) => bridge.acceptAck("ack", Buffer.from(JSON.stringify({schema:1, command_id:command.payload.command_id,actuator:command.actuator,result,...extra})));
  return { bridge, sent, replies, state, a, b, command, ack, advance: ms => { now += ms; state.recibidoEn = now; } };
}

test("solo el propietario con origen permitido puede mover motores", () => {
  const f = fixture();
  f.command("propulsion", {left_pct:30,right_pct:0}); assert.equal(f.sent.length,0);
  f.command("claim", {}, {...f.a,allowed:false}); assert.equal(f.sent.length,0);
  f.command("claim"); assert.equal(f.sent.length,3);
  assert.equal(f.sent[0].payload.left_pct,0); assert.equal(f.sent[1].payload.enabled,false);
  assert.equal(f.sent[2].actuator,"servo"); assert.equal(f.sent[2].payload.enabled,false);
  f.sent.forEach(c=>f.ack(c,"completed"));
  f.command("claim",{},f.b); assert.equal(f.replies.at(-1).reason,"control_busy");
  f.command("propulsion",{left_pct:30,right_pct:0},f.b); assert.equal(f.replies.at(-1).reason,"not_owner");
  f.command("propulsion",{left_pct:30,right_pct:0});
  const last=f.sent.at(-1); assert.equal(last.actuator,"propulsion");
  assert.deepEqual({...last.payload,command_id:"id"},{schema:1,command_id:"id",left_pct:30,right_pct:0,duration_ms:900});
  assert.equal(f.replies.at(-1).result,"sent");
  f.ack(last,"accepted"); assert.equal(f.bridge.pending.size,1);
  f.ack(last,"applied"); assert.equal(f.bridge.pending.size,0);
});

test("valores fuera de rango, retroceso y capacidades no verificadas no se publican", () => {
  const f=fixture(false);f.command("claim");f.sent.forEach(c=>f.ack(c,"completed"));const baseline=f.sent.length;
  for(const values of [{left_pct:-1,right_pct:0},{left_pct:101,right_pct:0},{left_pct:0.5,right_pct:0},{left_pct:NaN,right_pct:0},{left_pct:30,right_pct:0}])f.command("propulsion",values);
  assert.equal(f.sent.length,baseline);
  assert.equal(f.replies.at(-1).reason,"unsupported_capability");
  f.command("propulsion",{left_pct:30,right_pct:30}); assert.equal(f.sent.length,baseline+1);
});

test("la bomba utiliza un plazo finito y el apagado no incluye duración", () => {
  const f=fixture();f.command("claim");f.sent.forEach(c=>f.ack(c,"completed"));
  f.command("pump",{enabled:true,duration_ms:6000});assert.equal(f.replies.at(-1).result,"rejected");
  f.command("pump",{enabled:true,duration_ms:3000});const on=f.sent.at(-1);assert.equal(on.payload.duration_ms,3000);f.ack(on);
  f.state.actuadores.bombaEncendida=true;
  f.command("pump",{enabled:true,duration_ms:3000});assert.equal(f.replies.at(-1).reason,"busy");
  f.command("pump",{enabled:false});assert.equal(f.sent.at(-1).payload.enabled,false);assert.equal(Object.hasOwn(f.sent.at(-1).payload,"duration_ms"),false);
});

test("soltar el mando puede enviar cero mientras se confirma una orden previa", () => {
  const f=fixture();f.command("claim");f.sent.forEach(c=>f.ack(c,"completed"));
  f.command("propulsion",{left_pct:30,right_pct:0});
  f.command("propulsion",{left_pct:40,right_pct:0});assert.equal(f.replies.at(-1).reason,"busy");
  f.command("propulsion",{left_pct:0,right_pct:0});assert.equal(f.sent.at(-1).payload.left_pct,0);assert.equal(Object.hasOwn(f.sent.at(-1).payload,"duration_ms"),false);
});

test("perder el navegador o el heartbeat apaga ambos actuadores y libera el control", () => {
  for(const event of ["close","timeout","stop"]) {
    const f=fixture();f.command("claim");f.sent.forEach(c=>f.ack(c,"completed"));
    if(event==="close")f.bridge.close(f.a);
    if(event==="timeout"){f.advance(2100);f.bridge.tick();}
    if(event==="stop")f.command("stop",{},f.b);
    assert.equal(f.bridge.owner,null);
    assert.equal(f.sent.at(-3).payload.left_pct,0);assert.equal(f.sent.at(-3).payload.right_pct,0);
    assert.equal(f.sent.at(-2).actuator,"pump");assert.equal(f.sent.at(-2).payload.enabled,false);
    assert.equal(f.sent.at(-1).actuator,"servo");assert.equal(f.sent.at(-1).payload.enabled,false);
  }
});

test("la caída de MQTT descarta órdenes sin repetirlas tras reconectar", () => {
  const f=fixture();f.command("claim");f.sent.forEach(c=>f.ack(c,"completed"));
  f.command("propulsion",{left_pct:30,right_pct:0});const baseline=f.sent.length;
  f.state.conectado=false;f.bridge.disconnected();assert.equal(f.bridge.owner,null);assert.equal(f.bridge.pending.size,0);
  f.state.conectado=true;f.advance(1000);f.bridge.tick();assert.equal(f.sent.length,baseline);
  f.command("propulsion",{left_pct:30,right_pct:0});assert.equal(f.replies.at(-1).reason,"not_owner");
});

test("un ACK retenido o de otro actuador no confirma movimiento", () => {
  const f=fixture();f.command("claim");f.sent.forEach(c=>f.ack(c,"completed"));f.command("propulsion",{left_pct:30,right_pct:0});const last=f.sent.at(-1);
  const ack={schema:1,command_id:last.payload.command_id,actuator:"propulsion",result:"applied"};
  f.bridge.acceptAck("ack",Buffer.from(JSON.stringify(ack)),true);assert.equal(f.bridge.pending.size,1);
  f.ack(last,"applied",{actuator:"pump"});assert.equal(f.bridge.pending.size,1);
  f.advance(1600);f.bridge.tick();assert.equal(f.bridge.owner,null);assert.ok(f.replies.some(r=>r.reason==="ack_timeout"));
});

test("estado confirmado incluye bomba y motores; un estado retenido no se usa", () => {
  const t=new Telemetry("test",()=>10000);const topic=t.prefix+"state/actuators";
  const payload=Buffer.from(JSON.stringify({schema:1,propulsion:{available:true,left_pct:30,right_pct:0},pump:{available:true,enabled:true}}));
  assert.equal(t.accept(topic,payload,true),false);
  assert.equal(t.accept(topic,payload,false),true);
  assert.deepEqual(t.snapshot(true).actuadores,{disponible:true,izquierdoPct:30,derechoPct:0,bombaDisponible:true,bombaEncendida:true,
    servoDisponible:false,servoObjetivoDeg:null,servoPwmActivo:false,servoCalibrado:false});
});

test("servo solo acepta un objetivo entero o la liberación explícita", () => {
  const f=fixture();f.command("claim");f.sent.forEach(c=>f.ack(c,"completed"));
  const baseline=f.sent.length;
  for(const values of [{angle_deg:-1},{angle_deg:181},{angle_deg:90.5},{angle_deg:true},{angle_deg:NaN},
      {enabled:true},{angle_deg:90,enabled:false},{angle_deg:90,position:"open"},{}]) f.command("servo",values);
  assert.equal(f.sent.length,baseline);
  f.command("servo",{angle_deg:90});const move=f.sent.at(-1);
  assert.equal(move.actuator,"servo");assert.deepEqual({...move.payload,command_id:"id"},{schema:1,command_id:"id",angle_deg:90});
  f.command("servo",{angle_deg:95});assert.equal(f.replies.at(-1).reason,"busy");
  f.command("servo",{enabled:false});const release=f.sent.at(-1);
  assert.equal(release.actuator,"servo");assert.deepEqual({...release.payload,command_id:"id"},{schema:1,command_id:"id",enabled:false});
  f.ack(move);f.ack(release,"completed");
  f.state.actuadores.servoDisponible=false;
  f.command("servo",{angle_deg:80});assert.equal(f.replies.at(-1).reason,"actuator_unavailable");
});

test("telemetría conserva el objetivo del servo sin confundirlo con posición medida", () => {
  const t=new Telemetry("test",()=>10000);const topic=t.prefix+"state/actuators";
  const base={schema:1,propulsion:{available:true,left_pct:0,right_pct:0},pump:{available:true,enabled:false}};
  assert.equal(t.accept(topic,Buffer.from(JSON.stringify({...base,servo:{available:true,position:"unknown",calibrated:false,target_angle_deg:75,pwm_enabled:true}}))),true);
  assert.deepEqual(t.snapshot(true).actuadores,{disponible:true,izquierdoPct:0,derechoPct:0,bombaDisponible:true,bombaEncendida:false,
    servoDisponible:true,servoObjetivoDeg:75,servoPwmActivo:true,servoCalibrado:false});
  assert.equal(t.accept(topic,Buffer.from(JSON.stringify({...base,servo:{available:false,position:"unknown",reason:"not_calibrated"}}))),true);
  assert.equal(t.snapshot(true).actuadores.servoDisponible,false);
});
