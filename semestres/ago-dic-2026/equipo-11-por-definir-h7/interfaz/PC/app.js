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
// Archivo: interfaz/PC/app.js

const get = (id) => document.getElementById(id);
const all = (selector) => [...document.querySelectorAll(selector)];
const compassPoints = ["N", "NE", "E", "SE", "S", "SO", "O", "NO"];
const warningDistance = 20;
const knotsToMetresPerSecond = 1852 / 3600;
const decimal = new Intl.NumberFormat("es-MX", {
  minimumFractionDigits: 1,
  maximumFractionDigits: 1
});
const angleFormat = new Intl.NumberFormat("es-MX", { maximumFractionDigits: 1 });
const clockFormat = new Intl.DateTimeFormat("es-MX", {
  hour: "2-digit", minute: "2-digit", second: "2-digit", hourCycle: "h23"
});

const boat = {
  heading: 128,
  roll: 7,
  pitch: -3,
  oilLevel: 78,
  x: 0,
  y: 0,
  obstacleX: 14.18,
  obstacleY: 11.08
};
const motors = { left: false, right: false };
const input = { direction: 0, throttle: 0 };
const joystickResets = [];

const iconPaths = {
  waves: "M2 5c2.5 0 2.5-2 5-2s2.5 2 5 2 2.5-2 5-2 2.5 2 5 2M2 12c2.5 0 2.5-2 5-2s2.5 2 5 2 2.5-2 5-2 2.5 2 5 2M2 19c2.5 0 2.5-2 5-2s2.5 2 5 2 2.5-2 5-2 2.5 2 5 2",
  grid: "M3 3h7v9H3zM14 3h7v5h-7zM3 16h7v5H3zM14 12h7v9h-7z",
  control: "M8 7h8c3 0 4 2 5 5l1 4c.3 2-1.8 3-3.3 1.8L16 15H8l-2.7 2.8C3.8 19 1.7 18 2 16l1-4c1-3 2-5 5-5zM6 11h5M8.5 8.5v5M15 10h.1M18 12h.1",
  download: "M12 3v12m-4-4 4 4 4-4M4 15v5h16v-5",
  oil: "M3 7h15v10H3zM20 10h2v4h-2M7 10v4m4-4v4m4-4v4",
  speed: "M4 18a9 9 0 1 1 16 0M12 15l4-5M7 13h1m4-5v1m6 4h-1",
  heading: "M21 12a9 9 0 1 1-18 0 9 9 0 1 1 18 0zM16 8l-2.5 5.5L8 16l2.5-5.5z",
  radar: "M19 5a9 9 0 1 1-6-2M16 8a5.5 5.5 0 1 0 1.5 4M12 12l8-9M12 12h.1",
  pin: "M18 10c0 4.5-6 9-6 9s-6-4.5-6-9a6 6 0 1 1 12 0zM14 10a2 2 0 1 1-4 0 2 2 0 1 1 4 0z",
  shield: "M12 3l7 3v5c0 5-3.4 8-7 10-3.6-2-7-5-7-10V6zM9 12l2 2 4-4",
  warning: "M11 4a1.2 1.2 0 0 1 2 0l8 14a1 1 0 0 1-1 1.5H4A1 1 0 0 1 3 18zM12 9v4m0 3h.01",
  radio: "M7 7a7 7 0 0 0 0 10m10-10a7 7 0 0 1 0 10M4 4a11 11 0 0 0 0 16M20 4a11 11 0 0 1 0 16M10 10a3 3 0 0 0 0 4m4-4a3 3 0 0 1 0 4m-2-2h.01",
  stop: "M6 6h12v12H6z"
};

const icons = all("[data-icon]").map((element) => {
  const canvas = document.createElement("canvas");
  canvas.width = 48;
  canvas.height = 48;
  element.append(canvas);
  return {
    element,
    context: canvas.getContext("2d"),
    path: new Path2D(iconPaths[element.dataset.icon]),
    color: ""
  };
});

function renderIcons() {
  for (const icon of icons) {
    if (!icon.context) continue;
    const color = getComputedStyle(icon.element).color;
    if (icon.color === color) continue;

    icon.color = color;
    const { context } = icon;
    context.setTransform(2, 0, 0, 2, 0, 0);
    context.clearRect(0, 0, 24, 24);
    context.strokeStyle = color;
    context.lineWidth = 1.65;
    context.lineCap = "round";
    context.lineJoin = "round";
    context.stroke(icon.path);
  }
}

const fields = new Map();
function setText(selector, text) {
  if (!fields.has(selector)) fields.set(selector, all(selector));
  for (const element of fields.get(selector)) {
    if (element.textContent !== text) element.textContent = text;
  }
}

const panel = get("panel");
const control = get("control");
const dashboard = panel.querySelector(".dashboard");
const positionCard = get("position-card");
const joysticks = all(".joystick");
const motorControls = all("[data-motor]").map((row) => ({
  motor: row.dataset.motor,
  name: row.querySelector(".motor-name").textContent.toLowerCase(),
  state: row.querySelector(".motor-state"),
  button: row.querySelector(".motor-action")
}));
const connectionPills = all("[data-connection]");
const alerts = all("[data-alert]");
const systemIndicators = all("[data-system-dot]");
const journal = [];
let online = true;
let currentView;
let lastStep = performance.now();
let latestReading;
let mqttTelemetry = null;

function normalizeHeading(heading) {
  return (heading + 360) % 360;
}

function getReading() {
  if (mqttTelemetry?.modo === "esp32") {
    const reading = mqttTelemetry.lectura || {};
    return {
      time: new Date(mqttTelemetry.recibidoEn || Date.now()),
      speed: reading.velocidadKn, heading: reading.rumboDeg,
      roll: reading.escoraDeg, pitch: reading.cabeceoDeg,
      oilLevel: null, distance: reading.obstaculoM,
      latitude: reading.latitudDeg, longitude: reading.longitudDeg
    };
  }
  const east = boat.obstacleX - boat.x;
  const south = boat.obstacleY - boat.y;
  const distance = Math.hypot(east, south);
  const bearing = normalizeHeading(Math.atan2(east, -south) * 180 / Math.PI);
  const relativeBearing = normalizeHeading(bearing - boat.heading);
  const sectors = ["por proa", "a estribor", "por popa", "a babor"];
  return {
    time: new Date(),
    speed: Math.abs(input.throttle) * .08,
    heading: Math.round(boat.heading) % 360,
    roll: boat.roll,
    pitch: boat.pitch,
    oilLevel: boat.oilLevel,
    distance,
    obstacleSector: sectors[Math.round(relativeBearing / 90) % 4],
    latitude: 41.3758 - boat.y / 111320,
    longitude: 2.1824 + boat.x / (111320 * Math.cos(41.3758 * Math.PI / 180))
  };
}

function recordReading() {
  latestReading = getReading();
  journal.push(latestReading);
  if (journal.length > 3600) journal.shift();
}

function renderInclinationAxis(axis, degrees, positiveDirection, negativeDirection) {
  const magnitude = Number.isFinite(degrees) ? Math.round(Math.abs(degrees) * 10) / 10 : null;
  setText("#" + axis + "-reading", magnitude === null ? "—" : angleFormat.format(magnitude) + "°");
  const direction = degrees > 0 ? positiveDirection : negativeDirection;
  setText("#" + axis + "-detail", magnitude === null ? "Sin lectura" : magnitude === 0 ? "Nivelado" : direction);
}

function renderPanelSpeed(speed, source) {
  const hasSpeed = Number.isFinite(speed);
  setText("#panel-speed", hasSpeed ? decimal.format(speed) : "—");
  get("panel-speed-unit").hidden = !hasSpeed;
  setText("[data-speed-detail]", hasSpeed ? decimal.format(speed * 1.852) + " km/h · " + source : "Sin medición");
}

function renderMovementReadings({ speed, heading }) {
  if (mqttTelemetry?.modo === "esp32") return;
  setText("[data-speed]", decimal.format(speed));
  if (!mqttTelemetry) renderPanelSpeed(speed, "Simulada");
  setText("[data-heading]", String(heading));
  setText("[data-direction]", "° " + compassPoints[Math.round(heading / 45) % 8]);
}

function renderInclination() {
  const reading = mqttTelemetry?.lectura;
  const source = online ? "IMU simulada" : "Última lectura";
  setText("#inclination-source", mqttTelemetry?.fuente || source);
  renderInclinationAxis("roll", mqttTelemetry ? reading?.escoraDeg : latestReading.roll, "A estribor", "A babor");
  renderInclinationAxis("pitch", mqttTelemetry ? reading?.cabeceoDeg : latestReading.pitch, "Proa arriba", "Proa abajo");
}

function render() {
  if (mqttTelemetry?.modo === "esp32") {
    window.NautilusTelemetry.render(mqttTelemetry);
    return;
  }
  const { speed, distance, obstacleSector, latitude, longitude, time } = latestReading;
  const caution = online && distance <= warningDistance;
  const metres = String(Math.round(distance));
  const now = new Date();

  get("clock").dateTime = now.toISOString();
  get("clock").textContent = clockFormat.format(now);
  renderMovementReadings(latestReading);
  renderInclination();
  setText("[data-distance]", metres);
  setText("[data-obstacle-detail]", online ? obstacleSector + " · " + (caution ? "Precaución" : "Fuera del umbral") : "Última lectura recibida");
  setText("[data-alert-title]", online ? (caution ? "Objeto a " + metres + " m " + obstacleSector : "Obstáculo fuera del umbral") : "Enlace interrumpido");
  setText("[data-alert-detail]", online ? "Umbral de aviso: " + warningDistance + " m" : "El panel conserva los últimos datos recibidos.");
  setText("[data-gps]", online ? "Fijación 3D" : "Sin actualización");
  setText("[data-radio]", online ? "42 ms · −62 dBm" : "Enlace perdido");
  const propulsion = speed > 0 ? "Motores en marcha" : hasPropulsion() ? "Motores habilitados · En reposo" : "Motores apagados";
  setText("[data-propulsion]", online ? propulsion : "Sin confirmación");
  setText("[data-navigation-mode]", online ? "Manual" : "Sin enlace");
  setText("#gps-summary", online ? "GPS ±1.2 m · 14 satélites" : "Última posición GPS");
  setText("#coordinates", latitude.toFixed(4) + "° N · " + longitude.toFixed(4) + "° E");
  setText("#last-update", (online ? "Actualizado a las " : "Datos sin actualizar · ") + clockFormat.format(time));

  get("proximity").classList.toggle("caution", caution);
  panel.querySelector(".metrics").classList.toggle("stale", !online);
  for (const alert of alerts) {
    alert.classList.toggle("caution", caution);
    alert.classList.toggle("offline", !online);
  }
  for (const pill of connectionPills) {
    pill.classList.toggle("offline", !online);
  }
  setText("[data-connection] span:last-child", online ? "Enlace activo" : "Sin enlace");
  for (const indicator of systemIndicators) indicator.classList.toggle("offline", !online);
  renderIcons();
}

function advanceBoat() {
  const now = performance.now();
  const elapsed = Math.min((now - lastStep) / 1000, 2);
  lastStep = now;
  if (!online || mqttTelemetry?.modo === "esp32") return;

  const turn = input.direction * .4 * elapsed;
  const meanHeading = (boat.heading + turn / 2) * Math.PI / 180;
  const travelled = input.throttle * .08 * knotsToMetresPerSecond * elapsed;
  boat.heading = normalizeHeading(boat.heading + turn);
  boat.x += Math.sin(meanHeading) * travelled;
  boat.y -= Math.cos(meanHeading) * travelled;
}

function tick() {
  advanceBoat();
  if (online && mqttTelemetry?.modo !== "esp32") recordReading();
  render();
}

function showView(focusHeading = false) {
  const view = location.hash === "#control" ? "control" : "panel";
  if (view === currentView) return;

  if (currentView === "control") centerJoysticks();
  currentView = view;
  panel.hidden = view !== "panel";
  control.hidden = view !== "control";
  if (view === "control") {
    get("control-position-target").append(positionCard);
  } else {
    dashboard.prepend(positionCard);
  }
  for (const link of all("[data-view]")) {
    if (link.dataset.view === view) link.setAttribute("aria-current", "page");
    else link.removeAttribute("aria-current");
  }
  if (focusHeading) get(view + "-title").focus({ preventScroll: true });
  window.scrollTo(0, 0);
}

function hasPropulsion() {
  if (mqttTelemetry?.modo === "esp32") return window.NautilusControl?.canNavigate() ?? false;
  return motors.left || motors.right;
}

function renderCommandStatus() {
  if (mqttTelemetry?.modo === "esp32") return;
  if (!online) return;

  const moving = input.direction !== 0 || input.throttle !== 0;
  const idle = hasPropulsion() ? "En reposo · Mandos centrados" : "Enciende un motor para habilitar los mandos.";
  setText("#command-status", moving ? "Maniobra en curso · Suelta los mandos para volver al centro." : idle);
}

function describeInput(axis, value) {
  if (value === 0) return "Neutro";

  const positive = axis === "direction" ? "Estribor" : "Avance";
  const negative = axis === "direction" ? "Babor" : "Retroceso";
  return (value > 0 ? positive : negative) + " " + Math.abs(value) + "%";
}

function setJoystickValue(stick, value) {
  const { axis } = stick.dataset;
  if (mqttTelemetry?.modo === "esp32") {
    if (axis === "throttle") value = Math.max(0, value);
    window.NautilusControl?.setAxis(axis, value);
  }
  if (input[axis] === value) return;

  advanceBoat();
  input[axis] = value;
  const displacement = value * .26;
  const horizontal = axis === "direction";
  stick.style.setProperty(horizontal ? "--offset-x" : "--offset-y", (horizontal ? displacement : -displacement) + "%");
  stick.setAttribute("aria-valuenow", String(value));
  stick.setAttribute("aria-valuetext", describeInput(axis, value));
  if (online) {
    latestReading = getReading();
    renderMovementReadings(latestReading);
    renderCommandStatus();
  }
}

function setupJoystick(stick) {
  const horizontal = stick.dataset.axis === "direction";
  const keys = horizontal
    ? { ArrowLeft: -60, ArrowRight: 60, Home: -100, End: 100 }
    : { ArrowDown: -60, ArrowUp: 60, Home: -100, End: 100 };
  let pointerId = null;
  let heldKey = null;

  function center() {
    const capturedId = pointerId;
    pointerId = null;
    heldKey = null;
    stick.classList.remove("engaged");
    setJoystickValue(stick, 0);
    if (capturedId !== null && stick.hasPointerCapture(capturedId)) {
      stick.releasePointerCapture(capturedId);
    }
  }

  function updateFromPointer(event) {
    const bounds = stick.getBoundingClientRect();
    const displacement = horizontal
      ? (event.clientX - bounds.left - bounds.width / 2) / (bounds.width * .28)
      : (bounds.top + bounds.height / 2 - event.clientY) / (bounds.height * .28);
    const ratio = Math.min(Math.abs(displacement), 1);
    const value = ratio <= .12 ? 0 : Math.round((ratio - .12) / .88 * 100) * Math.sign(displacement);
    setJoystickValue(stick, value);
  }

  stick.addEventListener("pointerdown", (event) => {
    if (!online || !hasPropulsion() || pointerId !== null || event.button !== 0) return;

    event.preventDefault();
    heldKey = null;
    pointerId = event.pointerId;
    stick.setPointerCapture(pointerId);
    stick.classList.add("engaged");
    updateFromPointer(event);
  });
  stick.addEventListener("pointermove", (event) => {
    if (event.pointerId === pointerId) updateFromPointer(event);
  });
  for (const type of ["pointerup", "pointercancel", "lostpointercapture"]) {
    stick.addEventListener(type, (event) => {
      if (event.pointerId === pointerId) center();
    });
  }
  stick.addEventListener("keydown", (event) => {
    if (!online || !hasPropulsion() || !Object.hasOwn(keys, event.key) || pointerId !== null) return;

    event.preventDefault();
    if (event.repeat) return;
    heldKey = event.key;
    stick.classList.add("engaged");
    setJoystickValue(stick, keys[heldKey]);
  });
  stick.addEventListener("keyup", (event) => {
    if (event.key === heldKey) center();
  });
  stick.addEventListener("blur", center);
  joystickResets.push(center);
}

function centerJoysticks() {
  for (const reset of joystickResets) reset();
}

function renderControlAvailability() {
  const enabled = online && hasPropulsion();
  for (const stick of joysticks) stick.setAttribute("aria-disabled", String(!enabled));
  for (const { motor, name, state, button } of motorControls) {
    const running = motors[motor];
    const action = running ? "Apagar" : "Encender";
    const status = online ? (running ? "Encendido" : "Apagado") : "Sin enlace";
    if (state.textContent !== status) state.textContent = status;
    state.classList.toggle("running", online && running);
    if (button.textContent !== action) {
      button.textContent = action;
      button.setAttribute("aria-label", action + " " + name);
    }
    button.disabled = !online;
  }
  get("stop-boat").disabled = !online;
  setText("#helm-heading-label", online ? "Rumbo actual" : "Último rumbo");
  setText("#helm-speed-label", online ? "Velocidad actual" : "Última velocidad");
}

function toggleMotor(motor) {
  if (mqttTelemetry?.modo === "esp32") return window.NautilusControl?.toggleMotor(motor);
  if (!online) return;

  motors[motor] = !motors[motor];
  if (!hasPropulsion()) centerJoysticks();
  renderControlAvailability();
  renderCommandStatus();
  recordReading();
  render();
}

function toggleLink() {
  advanceBoat();
  if (online) recordReading();
  online = !online;
  setText("#toggle-link", online ? "Simular pérdida de enlace" : "Restablecer enlace simulado");

  if (online) {
    recordReading();
    setText("#command-status", "Enlace recuperado. Enciende un motor para maniobrar.");
  } else {
    motors.left = false;
    motors.right = false;
    centerJoysticks();
    setText("#command-status", "Enlace perdido. Mandos deshabilitados.");
  }
  renderControlAvailability();
  render();
}

function exportLog() {
  const header = "fecha_utc,velocidad_kn,rumbo_grados,aceite_porcentaje,obstaculo_m,latitud,longitud,escora_grados,cabeceo_grados";
  const value = (number, digits = 2) => Number.isFinite(number) ? number.toFixed(digits) : "";
  const rows = journal.map(({ time, speed, heading, oilLevel, distance, latitude, longitude, roll, pitch }) => [
    time.toISOString(), value(speed), value(heading), value(oilLevel), value(distance),
    value(latitude, 6), value(longitude, 6), value(roll), value(pitch)
  ].join(","));
  const csv = new Blob([header, "\r\n", rows.join("\r\n"), "\r\n"], { type: "text/csv;charset=utf-8" });
  const url = URL.createObjectURL(csv);
  const link = document.createElement("a");
  link.href = url;
  link.download = mqttTelemetry?.modo === "esp32" ? "nautilus-telemetria.csv" : "nautilus-registro-simulado.csv";
  document.body.append(link);
  link.click();
  link.remove();
  setTimeout(() => URL.revokeObjectURL(url), 3000);
}

for (const stick of joysticks) setupJoystick(stick);
for (const { motor, button } of motorControls) button.addEventListener("click", () => toggleMotor(motor));
get("stop-boat").addEventListener("click", () => {
  if (mqttTelemetry?.modo === "esp32") return window.NautilusControl?.stopAll();
  if (!online) return;
  centerJoysticks();
  recordReading();
  setText("#command-status", "Propulsión detenida en el simulador.");
  render();
});
get("toggle-link").addEventListener("click", toggleLink);
get("export-log").addEventListener("click", exportLog);
window.addEventListener("hashchange", () => showView(true));
window.addEventListener("blur", centerJoysticks);
window.addEventListener("nautilus:telemetry", (event) => {
  if (event.detail.modo === "esp32" && mqttTelemetry?.modo !== "esp32") {
    centerJoysticks();
    journal.length = 0;
  }
  mqttTelemetry = event.detail;
  if (mqttTelemetry.modo === "esp32") {
    latestReading = getReading();
    if (mqttTelemetry.dispositivoConectado && mqttTelemetry.recibidoEn) {
      journal.push(latestReading);
      if (journal.length > 3600) journal.shift();
    }
    render();
    return;
  }
  renderPanelSpeed(mqttTelemetry.lectura?.velocidadKn, mqttTelemetry.fuente);
  renderInclination();
});
document.addEventListener("visibilitychange", () => {
  if (document.hidden) centerJoysticks();
});

recordReading();
showView();
render();
setInterval(tick, 1000);
