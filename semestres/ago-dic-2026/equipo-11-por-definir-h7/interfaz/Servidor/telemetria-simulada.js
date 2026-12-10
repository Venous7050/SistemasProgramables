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
// Archivo: interfaz/Servidor/telemetria-simulada.js

// Vista de estado virtual: NO transforma datos en comandos ni controla firmware.
// Puerto MQTT read-only del simulador: nautilus/simulacion/v1/<id>/estado_actuadores
const ACTIONS = new Set(["DETENER", "BUSCAR", "GIRAR_IZQUIERDA", "GIRAR_DERECHA", "AVANZAR_SIMULADO", "RECOLECTAR_SIMULADO"]);
export class VirtualTelemetry {
  constructor(deviceId = "nautilus-01", { freshnessMs = 2500, clock = () => Date.now() } = {}) {
    // Id de dispositivo configurado por NAUTILUS, nunca un tópico de firmware.
    if (!/^[a-zA-Z0-9_-]{1,64}$/.test(deviceId)) throw new Error("ID de dispositivo inválido");
    this.topic = `nautilus/simulacion/v1/${deviceId}/estado_actuadores`;
    this.freshnessMs = freshnessMs;
    this.clock = clock;
    this.latest = null;
    this.receivedAt = null;
  }
  accept(topic, payload, {retain = false} = {}) {
    if (topic !== this.topic || retain || payload.length > 4096) return false;
    let data;
    try { data = JSON.parse(payload.toString("utf8")); } catch { return false; }
    if (!data || Array.isArray(data) || data.simulacion !== true || data.hardware !== false) return false;
    if (!ACTIONS.has(data.accion)) return false;
    for (const key of ["motor_izquierdo", "motor_derecho"]) {
      if (!Number.isInteger(data[key]) || data[key] < 0 || data[key] > 100) return false;
    }
    for (const key of ["servo_abierto", "bomba_encendida"]) {
      if (typeof data[key] !== "boolean") return false;
    }
    if (!Number.isSafeInteger(data.timestamp_ms) || data.timestamp_ms <= 0) return false;
    if (Math.abs(this.clock() - data.timestamp_ms) > 10000) return false;
    if (typeof data.motivo !== "string" || data.motivo.length > 150) return false;
    if (data.accion !== "RECOLECTAR_SIMULADO" && (data.servo_abierto || data.bomba_encendida)) return false;
    if ((data.motor_izquierdo > 0 || data.motor_derecho > 0) && (data.servo_abierto || data.bomba_encendida)) return false;
    this.latest = {
      accion: data.accion, motor_izquierdo: data.motor_izquierdo,
      motor_derecho: data.motor_derecho, servo_abierto: data.servo_abierto,
      bomba_encendida: data.bomba_encendida, motivo: data.motivo,
      timestamp_ms: data.timestamp_ms
    };
    this.receivedAt = this.clock();
    return true;
  }
  snapshot(brokerConnected = false) {
    const now = this.clock();
    const fresh = Boolean(brokerConnected && this.latest && Number.isFinite(this.receivedAt) && now - this.receivedAt <= this.freshnessMs);
    return {
      simulacion: true, hardware: false, mqttConectado: Boolean(brokerConnected),
      actualizado: fresh, edadMs: this.receivedAt === null ? null : Math.max(0, now - this.receivedAt),
      // Nunca exponer un estado viejo como una orden aún activa.
      estado: fresh ? this.latest : null
    };
  }
}
