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
// Archivo: interfaz/Servidor/telemetry.js

const degrees = 180 / Math.PI;
const isNumber = (value) => typeof value === "number" && Number.isFinite(value);
const inRange = (value, min, max) => isNumber(value) && value >= min && value <= max;

// X hacia proa, Y hacia babor y Z hacia arriba, según hal/imu.py.
// El panel expresa cabeceo positivo como proa arriba.
export function inclination(accel) {
  if (!accel || !["x", "y", "z"].every((axis) => isNumber(accel[axis]))) return null;
  const { x, y, z } = accel;
  if (Math.hypot(x, y, z) < 1e-6) return null;
  return {
    escoraDeg: Math.atan2(y, z) * degrees,
    cabeceoDeg: Math.atan2(x, Math.hypot(y, z)) * degrees
  };
}

export class Telemetry {
  constructor(deviceId, now = Date.now) {
    this.prefix = "nautilus/v1/" + deviceId + "/";
    this.deviceId = deviceId;
    this.now = now;
    this.sources = new Map();
    this.reportedOnline = null;
    this.statusConfirmed = false;
    this.receivedAt = null;
    this.actuators = null;
  }

  accept(topic, payload, retained = false) {
    if (!topic.startsWith(this.prefix) || payload.length > 4096) return false;
    let raw;
    try {
      raw = JSON.parse(payload.toString("utf8"));
    } catch {
      return false;
    }
    if (!raw || raw.schema !== 1) return false;
    const suffix = topic.slice(this.prefix.length);
    if (suffix === "status" && typeof raw.online === "boolean") {
      this.reportedOnline = raw.online;
      this.statusConfirmed = raw.online && !retained;
      if (!raw.online) {
        this.sources.clear();
        this.actuators = null;
        this.receivedAt = null;
      }
      return true;
    }
    if (suffix === "state/actuators" && raw.propulsion) {
      if (retained) return false;
      const { available, left_pct, right_pct } = raw.propulsion;
      if (typeof available !== "boolean" || !inRange(left_pct, -100, 100) || !inRange(right_pct, -100, 100)) return false;
      if (!raw.pump || typeof raw.pump.available !== "boolean" || typeof raw.pump.enabled !== "boolean") return false;
      const servo = raw.servo;
      const servoTarget = servo?.target_angle_deg ?? null;
      if (servo && (typeof servo.available !== "boolean"
        || (Object.hasOwn(servo, "pwm_enabled") && typeof servo.pwm_enabled !== "boolean")
        || (servoTarget !== null && !inRange(servoTarget, 0, 180))
        || (servo.pwm_enabled === true && servoTarget === null))) return false;
      this.actuators = { disponible: available, izquierdoPct: left_pct, derechoPct: right_pct,
        bombaDisponible: raw.pump.available, bombaEncendida: raw.pump.enabled,
        servoDisponible: servo?.available === true, servoObjetivoDeg: servoTarget,
        servoPwmActivo: servo?.pwm_enabled === true, servoCalibrado: servo?.calibrated === true };
      this.reportedOnline = true;
      this.statusConfirmed = !retained;
      return true;
    }
    if (retained || typeof raw.valid !== "boolean") return false;

    let data;
    let timeout;
    switch (suffix) {
      case "telemetry/imu": {
        const angles = raw.valid ? inclination(raw.accel_m_s2) : null;
        if (raw.valid && !angles) return false;
        data = { escoraDeg: angles?.escoraDeg ?? null, cabeceoDeg: angles?.cabeceoDeg ?? null };
        timeout = 3000;
        break;
      }
      case "telemetry/gps": {
        const fix = raw.valid && raw.fix === true;
        if (fix && (!inRange(raw.latitude_deg, -90, 90) || !inRange(raw.longitude_deg, -180, 180))) return false;
        const speed = raw.speed_knots ?? null;
        const course = raw.course_deg ?? null;
        if (speed !== null && !inRange(speed, 0, Infinity)) return false;
        if (course !== null && (!inRange(course, 0, 360) || course === 360)) return false;
        data = { gpsFix: fix, latitudDeg: fix ? raw.latitude_deg : null, longitudDeg: fix ? raw.longitude_deg : null,
          velocidadKn: fix ? speed : null, rumboDeg: fix ? course : null };
        timeout = 10000;
        break;
      }
      case "telemetry/ultrasonic/front":
        if (raw.valid && !inRange(raw.distance_cm, 0, 100000)) return false;
        data = { obstaculoM: raw.valid ? raw.distance_cm / 100 : null };
        timeout = 3000;
        break;
      case "telemetry/ultrasonic/tank":
        if (raw.valid && !inRange(raw.distance_cm, 0, 100000)) return false;
        data = { distanciaTanqueCm: raw.valid ? raw.distance_cm : null };
        timeout = 10000;
        break;
      case "telemetry/optical/tank": {
        const percent = raw.fill_percent ?? null;
        const distance = raw.distance_cm ?? null;
        const voltage = raw.voltage_v ?? null;
        if (raw.valid && percent !== null && !inRange(percent, 0, 100)) return false;
        if (raw.valid && distance !== null && !inRange(distance, 0, 100000)) return false;
        if (raw.valid && voltage !== null && !inRange(voltage, 0, 33)) return false;
        data = { nivelTanquePct: raw.valid ? percent : null,
          distanciaTanqueCm: raw.valid ? distance : null, voltajeNivelV: raw.valid ? voltage : null };
        timeout = 10000;
        break;
      }
      default:
        return false;
    }
    const now = this.now();
    this.sources.set(suffix, { data, time: now, timeout });
    this.receivedAt = now;
    this.reportedOnline = true;
    return true;
  }

  snapshot(brokerConnected) {
    const now = this.now();
    const recentTelemetry = this.receivedAt !== null && now - this.receivedAt < 10000;
    const connected = brokerConnected && this.reportedOnline !== false
      && (this.statusConfirmed || recentTelemetry);
    const reading = {
      escoraDeg: null, cabeceoDeg: null, velocidadKn: null, rumboDeg: null,
      gpsFix: false, latitudDeg: null, longitudDeg: null,
      obstaculoM: null, nivelTanquePct: null, distanciaTanqueCm: null, voltajeNivelV: null
    };
    const sources = {};
    for (const [source, sample] of this.sources) {
      const fresh = connected && now - sample.time < sample.timeout;
      sources[source] = { vigente: fresh, recibidoEn: sample.time };
      if (fresh) {
        Object.assign(reading, sample.data);
        if (source === "telemetry/gps" && now - sample.time >= 3000) {
          reading.velocidadKn = null;
          reading.rumboDeg = null;
        }
      }
    }
    return {
      modo: "esp32", dispositivo: this.deviceId, conectado: brokerConnected,
      dispositivoConectado: connected, recibidoEn: this.receivedAt,
      lectura: reading, fuentes: sources,
      actuadores: connected ? this.actuators : null
    };
  }
}
