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
// Archivo: interfaz/Movil/app.js

const get = (id) => document.getElementById(id);
const panel = get("panel");
const control = get("control");
const joysticks = control.querySelectorAll(".joystick");
const numberFormat = new Intl.NumberFormat("es-ES", {
  minimumFractionDigits: 1,
  maximumFractionDigits: 1
});
const angleFormat = new Intl.NumberFormat("es-ES", { maximumFractionDigits: 1 });
const compass = ["N", "NE", "E", "SE", "S", "SO", "O", "NO"];
const boat = { heading: 128, speed: 3.2, roll: 7, pitch: -3 };
const motors = { left: false, right: false };
const input = { direction: 0, throttle: 0 };
const joystickResets = [];
let currentView;
let animationFrame = null;
let lastFrame = 0;
let mqttTelemetry = null;

const icons = {
  waves: "M2 5c2.5 0 2.5-2 5-2s2.5 2 5 2 2.5-2 5-2 2.5 2 5 2M2 12c2.5 0 2.5-2 5-2s2.5 2 5 2 2.5-2 5-2 2.5 2 5 2M2 19c2.5 0 2.5-2 5-2s2.5 2 5 2 2.5-2 5-2 2.5 2 5 2",
  grid: "M3 3h7v9H3zM14 3h7v5h-7zM3 16h7v5H3zM14 12h7v9h-7z",
  oil: "M3 7h15v10H3zM20 10h2v4h-2M7 10v4m4-4v4m4-4v4",
  speed: "M4 18a9 9 0 1 1 16 0M12 15l4-5M7 13h1m4-5v1m6 4h-1",
  compass: "M21 12a9 9 0 1 1-18 0 9 9 0 1 1 18 0zM16 8l-2.5 5.5L8 16l2.5-5.5z",
  radar: "M19 5a9 9 0 1 1-6-2M16 8a5.5 5.5 0 1 0 1.5 4M12 12l8-9M12 12h.1",
  pin: "M18 10c0 4.5-6 9-6 9s-6-4.5-6-9a6 6 0 1 1 12 0zM14 10a2 2 0 1 1-4 0 2 2 0 1 1 4 0z",
  control: "M8 7h8c3 0 4 2 5 5l1 4c.3 2-1.8 3-3.3 1.8L16 15H8l-2.7 2.8C3.8 19 1.7 18 2 16l1-4c1-3 2-5 5-5zM6 11h5M8.5 8.5v5M15 10h.1M18 12h.1",
  back: "M20 12H4m0 0 7-7m-7 7 7 7",
  diagonal: "M6 18 18 6M8 6h10v10"
};

function drawIcons() {
  for (const element of document.querySelectorAll("[data-icon]")) {
    const canvas = document.createElement("canvas");
    canvas.width = 48;
    canvas.height = 48;
    const context = canvas.getContext("2d");
    if (!context) continue;

    context.scale(2, 2);
    context.strokeStyle = getComputedStyle(element).color;
    context.lineWidth = 1.75;
    context.lineCap = "round";
    context.lineJoin = "round";
    context.stroke(new Path2D(icons[element.dataset.icon]));
    element.append(canvas);
  }
}

function renderInclinationAxis(axis, degrees, positiveDirection, negativeDirection) {
  const magnitude = Number.isFinite(degrees) ? Math.round(Math.abs(degrees) * 10) / 10 : null;
  get(axis + "-reading").textContent = magnitude === null ? "—" : angleFormat.format(magnitude) + "°";
  const direction = degrees > 0 ? positiveDirection : negativeDirection;
  get(axis + "-detail").textContent = magnitude === null ? "Sin lectura" : magnitude === 0 ? "Nivelado" : direction;
}

function renderTelemetry() {
  if (mqttTelemetry?.modo === "esp32") {
    window.NautilusTelemetry.render(mqttTelemetry);
    return;
  }
  const heading = Math.round(boat.heading) % 360;
  get("heading").textContent = String(heading);
  get("heading-direction").textContent = "° " + compass[Math.round(heading / 45) % 8];

  const reading = mqttTelemetry?.lectura;
  const speed = mqttTelemetry ? reading?.velocidadKn : boat.speed;
  const hasSpeed = Number.isFinite(speed);
  const speedSource = mqttTelemetry?.fuente || "Simulada";
  get("speed").textContent = hasSpeed ? numberFormat.format(speed) : "—";
  get("speed-unit").hidden = !hasSpeed;
  get("speed-detail").textContent = hasSpeed
    ? numberFormat.format(speed * 1.852) + " km/h · " + speedSource
    : "Sin medición";
  get("inclination-source").textContent = mqttTelemetry?.fuente || "IMU simulada";
  renderInclinationAxis("roll", mqttTelemetry ? reading?.escoraDeg : boat.roll, "A estribor", "A babor");
  renderInclinationAxis("pitch", mqttTelemetry ? reading?.cabeceoDeg : boat.pitch, "Proa arriba", "Proa abajo");
}

function describeInput(axis, value) {
  if (value === 0) return "Neutro";

  const positive = axis === "direction" ? "Estribor" : "Avance";
  const negative = axis === "direction" ? "Babor" : "Retroceso";
  return (value > 0 ? positive : negative) + " " + Math.abs(value) + "%";
}

function hasPropulsion() {
  if (mqttTelemetry?.modo === "esp32") return window.NautilusControl?.canNavigate() ?? false;
  return motors.left || motors.right;
}

function renderCommand() {
  if (mqttTelemetry?.modo === "esp32") {
    window.NautilusTelemetry.render(mqttTelemetry);
    return;
  }
  const moving = input.direction !== 0 || input.throttle !== 0;
  const activeInputs = [];
  if (input.direction !== 0) activeInputs.push(describeInput("direction", input.direction));
  if (input.throttle !== 0) activeInputs.push(describeInput("throttle", input.throttle));

  get("movement-badge").classList.toggle("idle", !moving);
  get("movement-label").textContent = moving ? "Movimiento" : "En reposo";
  get("helm-status").classList.toggle("moving", moving);
  get("command-state").textContent = moving ? "Maniobra" : "En reposo";
  const idleDetail = hasPropulsion() ? "Mandos centrados" : "Motores apagados";
  get("command-detail").textContent = moving ? activeInputs.join(" · ") : idleDetail;
}

function simulateHeading(time) {
  const seconds = Math.max(0, Math.min((time - lastFrame) / 1000, .05));
  boat.heading = (boat.heading + seconds * input.direction * .4 + 360) % 360;
  lastFrame = time;
  animationFrame = requestAnimationFrame(simulateHeading);
}

function setJoystickValue(stick, value) {
  const { axis } = stick.dataset;
  if (mqttTelemetry?.modo === "esp32") {
    if (axis === "throttle") value = Math.max(0, value);
    window.NautilusControl?.setAxis(axis, value);
  }
  if (input[axis] === value) return;

  input[axis] = value;
  const displacement = value * .26;
  const horizontal = axis === "direction";
  stick.style.setProperty(horizontal ? "--offset-x" : "--offset-y", (horizontal ? displacement : -displacement) + "%");
  stick.setAttribute("aria-valuenow", String(value));
  stick.setAttribute("aria-valuetext", describeInput(axis, value));

  if (mqttTelemetry?.modo === "esp32") { renderCommand(); return; }
  if (!horizontal) boat.speed = Math.abs(value) * .08;
  if (input.direction !== 0 && animationFrame === null) {
    lastFrame = performance.now();
    animationFrame = requestAnimationFrame(simulateHeading);
  } else if (input.direction === 0 && animationFrame !== null) {
    cancelAnimationFrame(animationFrame);
    animationFrame = null;
  }
  renderCommand();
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
    if (!hasPropulsion() || pointerId !== null || event.button !== 0) return;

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
    if (!hasPropulsion() || !Object.hasOwn(keys, event.key) || pointerId !== null) return;

    event.preventDefault();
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

function setupMotor(row) {
  const { motor } = row.dataset;
  const name = row.querySelector(".motor-name").textContent.toLowerCase();
  const state = row.querySelector(".motor-state");
  const button = row.querySelector(".motor-action");

  button.addEventListener("click", () => {
    if (mqttTelemetry?.modo === "esp32") return window.NautilusControl?.toggleMotor(motor);
    const running = !motors[motor];
    motors[motor] = running;
    state.textContent = running ? "Encendido" : "Apagado";
    state.classList.toggle("running", running);
    const action = running ? "Apagar" : "Encender";
    button.textContent = action;
    button.setAttribute("aria-label", action + " " + name);

    const enabled = hasPropulsion();
    if (!enabled) centerJoysticks();
    for (const joystick of joysticks) joystick.setAttribute("aria-disabled", String(!enabled));
    get("helm-instructions").textContent = enabled
      ? "Arrastra los mandos para maniobrar."
      : "Enciende un motor para habilitar los mandos.";
    renderCommand();
  });
}

function showScreen(moveFocus = false) {
  const next = location.hash === "#control" ? "control" : "panel";
  if (next === currentView) return;

  centerJoysticks();
  currentView = next;
  panel.hidden = next !== "panel";
  control.hidden = next !== "control";
  if (next === "control") boat.speed = 0;
  renderTelemetry();
  renderCommand();
  if (moveFocus) get(next + "-title").focus({ preventScroll: true });
  window.scrollTo(0, 0);
}

for (const joystick of joysticks) setupJoystick(joystick);
for (const row of control.querySelectorAll("[data-motor]")) setupMotor(row);
window.addEventListener("hashchange", () => showScreen(true));
window.addEventListener("blur", centerJoysticks);
window.addEventListener("nautilus:telemetry", (event) => {
  if (event.detail.modo === "esp32" && mqttTelemetry?.modo !== "esp32") centerJoysticks();
  mqttTelemetry = event.detail;
  renderTelemetry();
});
document.addEventListener("visibilitychange", () => {
  if (document.hidden) centerJoysticks();
});

drawIcons();
showScreen();
