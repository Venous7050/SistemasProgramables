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
// Archivo: interfaz/Servidor/control-bridge.js

import { randomUUID } from "node:crypto";

const finitePercent = value => Number.isInteger(value) && value >= 0 && value <= 100;
const validId = value => typeof value === "string" && /^[\w-]{1,64}$/.test(value);
const stopValues = { propulsion: { left_pct: 0, right_pct: 0 }, pump: { enabled: false }, servo: { enabled: false } };

// Una conexión web tiene el mando. Los plazos de los motores se ejecutan también
// en la ESP32; ni el navegador ni el servidor renuevan una orden tras reconectar.
export class ControlBridge {
  constructor({ publish, getSnapshot, notify, changed = () => {}, independent = false, now = Date.now }) {
    Object.assign(this, { publish, getSnapshot, notify, changed, independent, now });
    this.owner = null;
    this.pending = new Map();
    this.rates = new WeakMap();
  }

  snapshot() {
    return { cliente: this.owner?.client.id ?? null, independiente: this.independent };
  }

  deviceLive() {
    const state = this.getSnapshot();
    return state.modo === "esp32" && state.conectado && state.dispositivoConectado
      && Number.isFinite(state.recibidoEn) && this.now() - state.recibidoEn < 4000;
  }

  reply(client, requestId, result, reason = null, extra = {}) {
    this.notify(client, { type: "control-result", requestId, result, reason, ...extra });
  }

  handle(client, message) {
    if (!validId(message?.requestId)) return;
    const { requestId, action } = message;
    const reject = reason => this.reply(client, requestId, "rejected", reason);
    if (!client.allowed) return reject("origin_not_allowed");
    if (message.type !== "control" || !["claim", "heartbeat", "release", "stop", "propulsion", "pump", "servo"].includes(action)) return reject("invalid_payload");
    const allowed = ["type", "requestId", "action", ...(action === "propulsion" ? ["left_pct", "right_pct"] : action === "pump" ? ["enabled", "duration_ms"] : action === "servo" ? ["angle_deg", "enabled"] : [])];
    if (Object.keys(message).some(key => !allowed.includes(key))) return reject("invalid_payload");
    const now = this.now();
    let rate = this.rates.get(client);
    if (!rate || now - rate.since >= 1000) this.rates.set(client, rate = { since: now, count: 0 });
    if (++rate.count > 25 && action !== "stop" && action !== "release") return reject("rate_limited");

    if (action === "stop") {
      // La parada está disponible también para otra pantalla que esté observando.
      this.release("stopped", true);
      this.reply(client, requestId, "released");
      return;
    }
    if (action === "release") {
      if (this.owner?.client === client) this.release("released");
      this.reply(client, requestId, "released");
      return;
    }
    if (!this.deviceLive()) return reject("device_offline");
    if (action === "claim") {
      if (this.owner && this.owner.client !== client) return reject("control_busy");
      if (!this.owner) {
        this.owner = { client, touched: now };
        // Sincronizar el estado no retenido del firmware al entrar al control.
        this.stopOutputs();
        this.changed();
      } else this.owner.touched = now;
      this.reply(client, requestId, "claimed");
      return;
    }
    if (this.owner?.client !== client) return reject("not_owner");
    this.owner.touched = now;
    if (action === "heartbeat") return;
    const state = this.getSnapshot().actuadores;
    let values;
    if (action === "propulsion") {
      if (!finitePercent(message.left_pct) || !finitePercent(message.right_pct)) return reject("out_of_range");
      if (!this.independent && message.left_pct !== message.right_pct) return reject("unsupported_capability");
      const moving = message.left_pct > 0 || message.right_pct > 0;
      if (moving && !state?.disponible) return reject("actuator_unavailable");
      values = { left_pct: message.left_pct, right_pct: message.right_pct, ...(moving ? { duration_ms: 900 } : {}) };
    } else if (action === "pump") {
      if (typeof message.enabled !== "boolean") return reject("invalid_payload");
      if (message.enabled && (!Number.isInteger(message.duration_ms) || message.duration_ms < 100 || message.duration_ms > 5000)) return reject("out_of_range");
      if (!message.enabled && Object.hasOwn(message, "duration_ms")) return reject("invalid_payload");
      if (message.enabled && !state?.bombaDisponible) return reject("actuator_unavailable");
      if (message.enabled && state.bombaEncendida) return reject("busy");
      values = { enabled: message.enabled, ...(message.enabled ? { duration_ms: message.duration_ms } : {}) };
    } else {
      const hasAngle = Object.hasOwn(message, "angle_deg");
      const hasEnabled = Object.hasOwn(message, "enabled");
      if (hasAngle === hasEnabled) return reject("invalid_payload");
      if (hasAngle) {
        if (!Number.isInteger(message.angle_deg) || message.angle_deg < 0 || message.angle_deg > 180) return reject("out_of_range");
        if (!state?.servoDisponible) return reject("actuator_unavailable");
        values = { angle_deg: message.angle_deg };
      } else {
        if (message.enabled !== false) return reject("invalid_payload");
        values = { enabled: false };
      }
    }
    // Una orden por actuador a la espera de confirmación; las paradas prevalecen.
    const stopping = action === "pump" || action === "servo" ? values.enabled === false : !values.left_pct && !values.right_pct;
    if (!stopping && [...this.pending.values()].some(item => item.actuator === action)) return reject("busy");
    this.issue(action, values, client, requestId);
  }

  issue(actuator, values, client = null, requestId = null) {
    const commandId = randomUUID();
    const record = { actuator, client, requestId, at: this.now() };
    this.pending.set(commandId, record);
    try {
      this.publish(actuator, { schema: 1, command_id: commandId, ...values }, error => {
        if (!error || !this.pending.has(commandId)) return;
        this.pending.delete(commandId);
        if (client) this.reply(client, requestId, "failed", "transport_error", { actuator });
        if (this.owner) this.release("transport_error");
      });
      if (client) this.reply(client, requestId, "sent", null, { actuator });
    } catch {
      this.pending.delete(commandId);
      if (client) this.reply(client, requestId, "failed", "transport_error", { actuator });
      if (this.owner) this.release("transport_error", false, false);
    }
  }

  acceptAck(topic, payload, retained = false) {
    if (retained || payload.length > 1024) return;
    let ack;
    try { ack = JSON.parse(payload.toString()); } catch { return; }
    const item = this.pending.get(ack?.command_id);
    if (!item || ack.schema !== 1 || ack.actuator !== item.actuator || !["accepted", "applied", "completed", "rejected", "failed", "duplicate"].includes(ack.result)) return;
    if (item.client) this.reply(item.client, item.requestId, ack.result, typeof ack.reason === "string" ? ack.reason : null, { actuator: ack.actuator });
    if (ack.result !== "accepted") this.pending.delete(ack.command_id);
  }

  stopOutputs() {
    if (!this.getSnapshot().conectado) return;
    for (const [actuator, values] of Object.entries(stopValues)) this.issue(actuator, values);
  }

  release(reason, alwaysStop = false, publishStop = true) {
    const previous = this.owner;
    this.owner = null;
    this.pending.clear();
    if (publishStop && (previous || alwaysStop)) this.stopOutputs();
    if (previous) this.reply(previous.client, null, "released", reason);
    this.changed();
  }

  close(client) {
    if (this.owner?.client === client) this.release("client_closed");
  }

  tick() {
    if (this.owner && (!this.deviceLive() || this.now() - this.owner.touched >= 2000)) {
      this.release("lease_expired");
    }
    for (const [id, item] of this.pending) {
      if (this.now() - item.at < 1500) continue;
      this.pending.delete(id);
      if (item.client) {
        this.reply(item.client, item.requestId, "failed", "ack_timeout", { actuator: item.actuator });
        this.release("ack_timeout");
        break;
      }
    }
  }

  disconnected() { this.release("broker_offline", false, false); }
}
