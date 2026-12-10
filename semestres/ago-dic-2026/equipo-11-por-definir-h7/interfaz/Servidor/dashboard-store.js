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
// Archivo: interfaz/Servidor/dashboard-store.js

import { createHash, timingSafeEqual } from "node:crypto";

export function validToken(header, token) {
  if (!token || token.length < 32 || typeof header !== "string") return false;
  const a = Buffer.from(header);
  const b = Buffer.from("Bearer " + token);
  return a.length === b.length && timingSafeEqual(a, b);
}

export function parseDecision(raw) {
  if (!raw || typeof raw !== "object" || Array.isArray(raw)) throw new Error("Se requiere un objeto JSON");
  const text = (key, max) => {
    if (typeof raw[key] !== "string" || !raw[key].trim() || raw[key].length > max) throw new Error("Campo inválido: " + key);
    return raw[key].trim();
  };
  const id = text("id", 80);
  if (!/^[a-zA-Z0-9_-]+$/.test(id)) throw new Error("id solo admite letras, números, guiones y guion bajo");
  const timestampEvento = raw.timestampEvento;
  if (!Number.isSafeInteger(timestampEvento) || timestampEvento < 946684800000 || timestampEvento > Date.now() + 300000) throw new Error("timestampEvento debe ser Unix en milisegundos");
  const severidad = raw.severidad;
  if (!["info", "advertencia", "critica"].includes(severidad)) throw new Error("Severidad inválida");
  const confianza = raw.confianza ?? null;
  if (confianza !== null && (!Number.isFinite(confianza) || confianza < 0 || confianza > 1)) throw new Error("confianza debe estar entre 0 y 1");
  return { id, timestampEvento, accion: text("accion", 120), motivo: text("motivo", 1000), modelo: text("modelo", 100), severidad, confianza, origen: "python-ia" };
}

export class DashboardStore {
  constructor(database, onChange = () => {}, root = "nautilus") {
    this.db = database;
    this.root = database?.ref(root);
    this.onChange = onChange;
    this.state = { estado: database ? "conectando" : "sin_configurar", historial: [], decisiones: [], errorGuardado: false };
    this.lastStored = 0;
    this.lastReceived = null;
    this.writing = false;
    this.subscriptions = [];
  }
  start() {
    if (!this.db) return;
    const listen = (ref, callback) => {
      ref.on("value", callback, () => { this.state.estado = "error"; this.onChange(); });
      this.subscriptions.push([ref, callback]);
    };
    listen(this.db.ref(".info/connected"), snapshot => {
      this.state.estado = snapshot.val() ? "conectado" : "desconectado";
      this.onChange();
    });
    for (const [path, key, count] of [["historialTelemetria", "historial", 300], ["decisionesIA", "decisiones", 50]]) {
      listen(this.root.child(path).limitToLast(count), snapshot => {
        const values = [];
        snapshot.forEach(child => { values.push({ ...child.val(), clave: child.key }); });
        this.state[key] = values;
        this.onChange();
      });
    }
  }
  stop() { for (const [ref, callback] of this.subscriptions) ref.off("value", callback); }
  async recordTelemetry(snapshot) {
    if (!this.root || this.state.estado !== "conectado" || this.writing || !snapshot.dispositivoConectado || !snapshot.recibidoEn) return;
    if (snapshot.recibidoEn === this.lastReceived || Date.now() - this.lastStored < 5000) return;
    const reading = snapshot.lectura;
    if (!reading || !Object.values(reading).some(value => typeof value === "number" && Number.isFinite(value))) return;
    this.writing = true;
    try {
      await this.root.child("historialTelemetria").push().set({
        timestamp: { ".sv": "timestamp" }, recibidoEn: snapshot.recibidoEn,
        dispositivo: snapshot.dispositivo, origen: "mqtt", lectura: reading
      });
      this.lastStored = Date.now();
      this.lastReceived = snapshot.recibidoEn;
      this.state.errorGuardado = false;
    } catch {
      this.state.errorGuardado = true;
    } finally { this.writing = false; this.onChange(); }
  }
  async recordDecision(raw) {
    const decision = parseDecision(raw);
    if (!this.root || this.state.estado !== "conectado") {
      const error = new Error("Firebase no disponible; conserva y reintenta el evento"); error.status = 503; throw error;
    }
    const huella = createHash("sha256").update(JSON.stringify(decision)).digest("hex");
    const key = String(decision.timestampEvento).padStart(13, "0") + "_" + decision.id;
    const result = await this.root.child("decisionesIA/" + key).transaction(current => {
      if (current !== null) return;
      return { ...decision, timestamp: { ".sv": "timestamp" }, huella };
    });
    if (!result.committed && result.snapshot.val()?.huella !== huella) {
      const error = new Error("El identificador ya existe con otro contenido"); error.status = 409; throw error;
    }
    return { guardada: true, duplicada: !result.committed, clave: key };
  }
}

export async function receiveDecision(request, response, store, token) {
  const reply = (code, body) => { if (!response.destroyed) response.writeHead(code, { "Content-Type": "application/json", "Cache-Control": "no-store" }).end(JSON.stringify(body)); };
  if (!validToken(request.headers.authorization, token)) { reply(401, { error: "Autorización requerida" }); return; }
  let length = 0;
  const chunks = [];
  request.setTimeout(10000, () => request.destroy());
  for await (const chunk of request) {
    length += chunk.length;
    if (length > 8192) { reply(413, { error: "Mensaje demasiado grande" }); return; }
    chunks.push(chunk);
  }
  let raw;
  try { raw = JSON.parse(Buffer.concat(chunks).toString("utf8")); parseDecision(raw); }
  catch (error) { reply(400, { error: error.message }); return; }
  if (!store) { reply(503, { error: "Firebase aún no está listo" }); return; }
  let timeout;
  try {
    const result = await Promise.race([
      store.recordDecision(raw),
      new Promise((_, reject) => { timeout = setTimeout(() => { const e = new Error("Confirmación pendiente; reintenta el mismo evento"); e.status = 503; reject(e); }, 10000); })
    ]);
    reply(result.duplicada ? 200 : 201, result);
  } catch (error) { reply(error.status || 503, { error: error.status ? error.message : "No se pudo confirmar el registro; reintenta el mismo evento" }); }
  finally { clearTimeout(timeout); }
}
