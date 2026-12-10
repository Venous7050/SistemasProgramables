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
// Archivo: interfaz/Servidor/control.js

(() => {
  const all = selector => [...document.querySelectorAll(selector)];
  const get = id => document.getElementById(id);
  const helm = document.querySelector("#control .helm");
  if (!helm) return;
  const session = document.createElement("div");
  session.className = "remote-session";
  session.innerHTML = '<button type="button" class="remote-button" id="take-control" disabled>Usar controles</button><span id="remote-session-state" role="status">Conectando…</span>';
  helm.querySelector(".joysticks").before(session);
  const limit = document.createElement("label");
  limit.className = "power-limit";
  limit.innerHTML = '<span>Potencia máxima <output id="power-limit-value">30%</output></span><input id="power-limit" type="range" min="10" max="100" step="5" value="30" disabled>';
  session.after(limit);
  const pump = document.createElement("div");
  pump.className = "pump-row";
  pump.innerHTML = '<div><h3>Bomba</h3><p id="pump-state" role="status">Sin confirmación</p></div><button type="button" class="remote-button" id="pump-action" disabled>Activar 3 s</button>';
  helm.querySelector(".propulsion").append(pump);
  if (!get("stop-boat")) {
    const stop = document.createElement("button");
    stop.type = "button";
    stop.id = "stop-boat";
    stop.className = "remote-button remote-stop";
    stop.textContent = "Detener todo";
    stop.disabled = true;
    helm.querySelector(".propulsion").after(stop);
    stop.addEventListener("click", () => stopAll());
  }
  const servo = document.createElement("section");
  servo.className = "servo-card";
  servo.setAttribute("aria-labelledby", "servo-title");
  servo.innerHTML = '<div class="servo-heading"><div><h3 id="servo-title">Servomotor</h3><p id="servo-state" role="status">Sin confirmación</p></div><output id="servo-angle-value" for="servo-angle">90°</output></div>'
    + '<label class="servo-label" for="servo-angle">Ángulo objetivo</label><input id="servo-angle" type="range" min="0" max="180" step="5" value="90" disabled>'
    + '<div class="servo-scale"><span>0°</span><span>90°</span><span>180°</span></div>'
    + '<div class="servo-actions"><button type="button" class="remote-button servo-move" id="servo-move" disabled>Mover a 90°</button><button type="button" class="remote-button" id="servo-release" disabled>Liberar servo</button></div>'
    + '<p class="servo-note">Se muestra el ángulo solicitado, no la posición medida.</p>';
  helm.querySelector(".propulsion").after(servo);
  const feedback = document.createElement("p");
  feedback.id = "remote-feedback";
  feedback.className = "remote-feedback";
  feedback.setAttribute("role", "status");
  get("stop-boat").after(feedback);

  let snapshot = null;
  let clientId = null;
  let released = false;
  let sequence = 0;
  let status = "";
  let failureMessage = "";
  let lastSentAt = 0;
  let lastPower = { left_pct: 0, right_pct: 0 };
  const armed = { left: false, right: false };
  const axes = { direction: 0, throttle: 0 };
  const pending = new Map();
  const live = () => snapshot?.modo === "esp32" && snapshot.conectado && snapshot.dispositivoConectado;
  const owns = () => live() && !released && clientId && snapshot.control?.cliente === clientId;
  const visible = () => !document.hidden && location.hash === "#control";

  function send(action, values = {}) {
    const requestId = Date.now().toString(36) + "-" + (++sequence).toString(36);
    if (!window.NautilusTelemetry.sendControl({ type: "control", requestId, action, ...values })) {
      status = "Servidor desconectado. Vuelve a conectar los controles.";
      return null;
    }
    if (!["heartbeat", "release"].includes(action)) pending.set(requestId, { action, at: Date.now() });
    return requestId;
  }

  function resetLocal() {
    armed.left = armed.right = false;
    axes.direction = axes.throttle = 0;
    lastPower = { left_pct: 0, right_pct: 0 };
    for (const stick of all(".joystick")) {
      stick.style.setProperty("--offset-x", "0%");
      stick.style.setProperty("--offset-y", "0%");
      stick.classList.remove("engaged");
      stick.setAttribute("aria-valuenow", "0");
      stick.setAttribute("aria-valuetext", "Neutro");
    }
  }

  function power() {
    const base = Math.round(axes.throttle * Number(get("power-limit").value) / 100);
    const direction = snapshot?.control?.independiente ? axes.direction : 0;
    return {
      left_pct: armed.left ? Math.round(base * (direction < 0 ? 1 + direction / 100 : 1)) : 0,
      right_pct: armed.right ? Math.round(base * (direction > 0 ? 1 - direction / 100 : 1)) : 0
    };
  }

  function drive(force = false) {
    if (!owns() || !visible()) return;
    const values = power();
    const stopping = !values.left_pct && !values.right_pct;
    const wasMoving = lastPower.left_pct > 0 || lastPower.right_pct > 0;
    if (stopping && !wasMoving && !force) return;
    if (!stopping && (Date.now() - lastSentAt < 150 || [...pending.values()].some(item => item.action === "propulsion"))) return;
    if (!send("propulsion", values)) return;
    lastPower = values;
    lastSentAt = Date.now();
  }

  function canNavigate() { return Boolean(owns() && snapshot.actuadores?.disponible && (armed.left || armed.right)); }

  function setAxis(axis, value) {
    if (!Object.hasOwn(axes, axis)) return;
    axes[axis] = axis === "throttle" ? Math.max(0, Math.min(100, value)) : Math.max(-100, Math.min(100, value));
    drive();
  }

  function toggleMotor(motor) {
    if (!owns() || !snapshot.actuadores?.disponible || !Object.hasOwn(armed, motor)) return;
    if (snapshot.control.independiente) armed[motor] = !armed[motor];
    else armed.left = armed.right = !(armed.left || armed.right);
    drive();
    render(snapshot);
  }

  function release() {
    failureMessage = "";
    if (owns()) send("release");
    released = true;
    pending.clear();
    resetLocal();
    render(snapshot);
  }

  function stopAll() {
    if (!live()) return;
    send("stop");
    released = true;
    resetLocal();
    status = "Parada enviada. Esperando el estado de la ESP32.";
    render(snapshot);
  }

  function render(next) {
    if (!next || next.modo !== "esp32") return;
    snapshot = next;
    const owned = Boolean(owns());
    const busy = live() && snapshot.control?.cliente && !owned;
    if (!owned) resetLocal();
    const state = snapshot.actuadores;
    const take = get("take-control");
    take.textContent = owned ? "Liberar control" : "Usar controles";
    take.disabled = !live() || Boolean(busy);
    get("remote-session-state").textContent = !live() ? "Esperando ESP32" : owned ? "Control de esta pantalla" : busy ? "Otra pantalla tiene el control" : "Disponible";
    get("power-limit").disabled = !owned;
    for (const row of all("[data-motor]")) {
      const side = row.dataset.motor;
      const value = side === "left" ? state?.izquierdoPct : state?.derechoPct;
      const moving = Number.isFinite(value) && value !== 0;
      const label = !live() || !state ? "Sin confirmación" : !state.disponible ? "No disponible" : moving ? "En marcha · " + value + "%" : armed[side] && owned ? "Habilitado · En reposo" : "Apagado";
      row.querySelector(".motor-state").textContent = label;
      row.querySelector(".motor-state").classList.toggle("running", moving);
      const button = row.querySelector(".motor-action");
      button.textContent = armed[side] && owned ? "Deshabilitar" : "Habilitar";
      button.setAttribute("aria-label", button.textContent + " " + row.querySelector(".motor-name").textContent.toLowerCase());
      button.disabled = !owned || !state?.disponible;
    }
    for (const stick of all(".joystick")) {
      const enabled = canNavigate() && (stick.dataset.axis !== "direction" || snapshot.control?.independiente);
      stick.setAttribute("aria-disabled", String(!enabled));
      if (stick.dataset.axis === "throttle") stick.setAttribute("aria-valuemin", "0");
    }
    const running = Boolean(state && (state.izquierdoPct || state.derechoPct));
    const instructions = !owned ? "Pulsa Usar controles para maniobrar." : !state ? "Esperando confirmación de los actuadores…" : canNavigate() ? "Mantén Potencia hacia arriba para avanzar. Al soltar se detienen los motores." : "Habilita un motor y mantén el mando Potencia para moverlo.";
    for (const node of all("#command-status, #helm-instructions")) node.textContent = instructions;
    for (const node of all("#command-state, #movement-label")) node.textContent = running ? "En marcha" : "En reposo";
    if (get("command-detail")) get("command-detail").textContent = state ? "Izq. " + state.izquierdoPct + "% · Der. " + state.derechoPct + "%" : "Esperando estado";
    get("helm-status")?.classList.toggle("moving", running);
    get("movement-badge")?.classList.toggle("idle", !running);
    const pumpPending = [...pending.values()].some(item => item.action === "pump");
    get("pump-state").textContent = !live() || !state ? "Sin confirmación" : !state.bombaDisponible ? "No disponible" : state.bombaEncendida ? "Encendida · Ciclo de 3 s" : "Apagada";
    get("pump-state").classList.toggle("running", Boolean(state?.bombaEncendida));
    get("pump-action").textContent = state?.bombaEncendida ? "Apagar" : "Activar 3 s";
    get("pump-action").disabled = !owned || !state?.bombaDisponible || pumpPending;
    const servoPending = [...pending.values()].some(item => item.action === "servo");
    const servoTarget = state?.servoObjetivoDeg;
    get("servo-state").textContent = !live() || !state ? "Sin confirmación" : !state.servoDisponible ? "No disponible" : state.servoPwmActivo
      ? "Señal activa · Objetivo: " + servoTarget + "°"
      : servoTarget === null ? "Señal liberada · Sin objetivo" : "Señal liberada · Último objetivo: " + servoTarget + "°";
    get("servo-state").classList.toggle("running", Boolean(state?.servoPwmActivo));
    get("servo-angle").disabled = !owned || !state?.servoDisponible || servoPending;
    get("servo-move").disabled = !owned || !state?.servoDisponible || servoPending;
    get("servo-release").disabled = !owned || (!state?.servoPwmActivo && !servoPending);
    get("stop-boat").textContent = "Detener todo";
    get("stop-boat").disabled = !live();
    get("remote-feedback").textContent = status;
    for (const node of all("[data-navigation-mode]")) node.textContent = "Manual · ESP32";
    const throttleLabel = get("throttle-label");
    if (throttleLabel) throttleLabel.textContent = "Potencia";
    get("throttle-help").textContent = "Mantén el mando hacia arriba o la flecha arriba para avanzar. Al soltar se detienen los motores. El protocolo actual permite avance.";
    for (const node of all("#neutral-help, .neutral-help")) node.textContent = "Suelta Potencia para detener los motores. Detener todo también apaga la bomba.";
  }

  get("take-control").addEventListener("click", () => {
    if (owns()) return release();
    released = false;
    failureMessage = "";
    status = "Conectando controles y consultando el estado de la ESP32…";
    send("claim");
    render(snapshot);
  });
  get("power-limit").addEventListener("input", () => {
    get("power-limit-value").textContent = get("power-limit").value + "%";
    drive();
  });
  get("pump-action").addEventListener("click", () => {
    if (!owns()) return;
    const enabled = !snapshot.actuadores?.bombaEncendida;
    send("pump", enabled ? { enabled: true, duration_ms: 3000 } : { enabled: false });
    status = "Orden de bomba enviada. Esperando confirmación…";
    render(snapshot);
  });
  get("servo-angle").addEventListener("input", () => {
    const angle = get("servo-angle").value;
    get("servo-angle-value").textContent = angle + "°";
    get("servo-move").textContent = "Mover a " + angle + "°";
  });
  get("servo-move").addEventListener("click", () => {
    if (!owns() || !snapshot.actuadores?.servoDisponible) return;
    if (!send("servo", { angle_deg: Number(get("servo-angle").value) })) return;
    status = "Orden de servo enviada. Esperando confirmación…";
    render(snapshot);
  });
  get("servo-release").addEventListener("click", () => {
    if (!owns()) return;
    if (!send("servo", { enabled: false })) return;
    status = "Liberando la señal del servo…";
    render(snapshot);
  });

  const reasons = {
    device_offline: "La ESP32 no está enviando datos recientes.",
    control_busy: "Otra pantalla tiene el control. Libéralo allí primero.",
    not_owner: "Vuelve a pulsar Usar controles.",
    actuator_unavailable: "La ESP32 no tiene disponible ese actuador.",
    unsupported_capability: "La ESP32 aún no tiene habilitado el control independiente.",
    unsafe_state: "La ESP32 rechazó la orden por su estado actual.",
    busy: "Espera a que termine la orden anterior.",
    ack_timeout: "La ESP32 no confirmó la orden. Los controles se han detenido.",
    transport_error: "Se perdió la conexión al enviar la orden.",
    lease_expired: "Control liberado por falta de comunicación.",
    broker_offline: "Mosquitto se desconectó. Vuelve a conectar los controles."
  };
  window.addEventListener("nautilus:control", event => {
    const message = event.detail;
    if (message.type === "control-session") { clientId = message.clientId; released = false; return; }
    if (message.result !== "sent" && message.result !== "accepted") pending.delete(message.requestId);
    if (["failed", "rejected", "duplicate"].includes(message.result)) {
      status = reasons[message.reason] || "La orden no pudo aplicarse: " + (message.reason || message.result);
      if (message.reason !== "busy") {
        failureMessage = status;
        if (owns()) send("release");
        released = true;
        pending.clear();
        resetLocal();
      }
    } else if (message.result === "released") {
      released = true;
      pending.clear();
      resetLocal();
      status = failureMessage || reasons[message.reason] || "Control liberado. Comprueba el estado confirmado de los actuadores.";
    } else if (message.result === "applied" || message.result === "completed") status = message.actuator === "servo" ? "Orden del servo confirmada por la ESP32." : "Orden confirmada por la ESP32.";
    else if (message.result === "claimed") status = "Control conectado. Puedes habilitar motores, activar la bomba o mover el servo.";
    render(snapshot);
  });
  window.addEventListener("nautilus:telemetry", event => render(event.detail));
  window.addEventListener("blur", release);
  window.addEventListener("pagehide", release);
  window.addEventListener("hashchange", () => { if (!visible()) release(); });
  document.addEventListener("visibilitychange", () => { if (document.hidden) release(); });
  document.addEventListener("keydown", event => { if (event.key === "Escape" && !document.querySelector("dialog[open]") && live()) stopAll(); });
  setInterval(() => {
    if (!owns()) return;
    if (!visible()) return release();
    send("heartbeat");
    drive();
    for (const [id, item] of pending) if (Date.now() - item.at > 2500) { pending.delete(id); status = reasons.ack_timeout; release(); break; }
  }, 350);

  window.NautilusControl = { render, canNavigate, setAxis, toggleMotor, stopAll };
})();
