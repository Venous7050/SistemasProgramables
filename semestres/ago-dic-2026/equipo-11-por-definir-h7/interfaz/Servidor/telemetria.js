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
// Archivo: interfaz/Servidor/telemetria.js

(() => {
  const number = new Intl.NumberFormat("es-MX", { maximumFractionDigits: 1 });
  const text = (selector, value) => {
    for (const element of document.querySelectorAll(selector)) {
      if (element.textContent !== String(value)) element.textContent = value;
    }
  };
  const field = (key, value) => text('[data-live="' + key + '"]', value);
  const format = (value) => Number.isFinite(value) ? number.format(value) : "—";

  function renderAngle(axis, value, positive, negative) {
    const magnitude = Number.isFinite(value) ? Math.round(Math.abs(value) * 10) / 10 : null;
    text("#" + axis + "-reading", magnitude === null ? "—" : format(magnitude) + "°");
    text("#" + axis + "-detail", magnitude === null ? "Sin lectura" : magnitude === 0 ? "Nivelado" : value > 0 ? positive : negative);
  }

  function render(snapshot) {
    const reading = snapshot.lectura || {};
    const connected = snapshot.dispositivoConectado;
    const connection = connected ? "ESP32 conectada" : snapshot.conectado ? "Esperando ESP32" : snapshot.fuente;
    field("mode", "ESP32 · En vivo");
    field("panelSubtitle", "Telemetría de " + snapshot.dispositivo);
    field("controlSubtitle", "Telemetría y control de la ESP32");
    field("connection", connection);
    text("[data-connection] span:last-child", connection);
    for (const pill of document.querySelectorAll("[data-connection]")) pill.classList.toggle("offline", !connected);
    const mobileConnection = document.getElementById("device-connection");
    if (mobileConnection) {
      mobileConnection.classList.toggle("green", Boolean(connected));
      mobileConnection.classList.toggle("orange", !connected);
    }
    renderAngle("roll", reading.escoraDeg, "A estribor", "A babor");
    renderAngle("pitch", reading.cabeceoDeg, "Proa arriba", "Proa abajo");
    const hasAngles = Number.isFinite(reading.escoraDeg) && Number.isFinite(reading.cabeceoDeg);
    text("#inclination-source", hasAngles ? "Acelerómetro · ESP32" : "Sin lectura IMU");
    text("#panel-speed, #speed, [data-speed]", format(reading.velocidadKn));
    text("[data-speed-detail], #speed-detail", Number.isFinite(reading.velocidadKn)
      ? format(reading.velocidadKn * 1.852) + " km/h · GPS" : connected ? "Esperando velocidad GPS" : "Sin conexión con ESP32");
    for (const unit of document.querySelectorAll("#panel-speed-unit, #speed-unit")) unit.hidden = !Number.isFinite(reading.velocidadKn);
    text("#heading, [data-heading]", format(reading.rumboDeg));
    text("#heading-direction, [data-direction]", Number.isFinite(reading.rumboDeg) ? "°" : "");
    field("headingLabel", "Curso GPS");
    field("headingSource", Number.isFinite(reading.rumboDeg)
      ? (Number.isFinite(reading.velocidadKn) && reading.velocidadKn < 0.5 ? "Curso GPS · Baja velocidad" : "Dirección del desplazamiento")
      : connected ? "Disponible al desplazarse con GPS" : "Sin conexión con ESP32");
    text("#helm-speed-label", "Velocidad GPS");
    text("#helm-heading-label", "Curso GPS");
    const fix = reading.gpsFix === true && Number.isFinite(reading.latitudDeg) && Number.isFinite(reading.longitudDeg);
    const stored = snapshot.firebase?.gps;
    const saved = !fix && Number.isFinite(stored?.latitudDeg) && Number.isFinite(stored?.longitudDeg);
    const latitude = fix ? reading.latitudDeg : saved ? stored.latitudDeg : null;
    const longitude = fix ? reading.longitudDeg : saved ? stored.longitudDeg : null;
    const gps = fix ? "Posición GPS en vivo" : saved ? "Posición guardada · Firebase" : "Sin posición GPS";
    const coordinates = latitude === null
      ? "Sin coordenadas"
      : Math.abs(latitude).toFixed(6) + "° " + (latitude >= 0 ? "N" : "S")
        + " · " + Math.abs(longitude).toFixed(6) + "° " + (longitude >= 0 ? "E" : "O");
    field("coordinates", coordinates);
    field("gps", gps);
    text("#coordinates", coordinates);
    text("#gps-summary, [data-gps]", gps);
    text("[data-radio]", snapshot.conectado ? "Broker MQTT conectado" : "Broker sin conexión");
    field("transport", connection);
    const distance = reading.obstaculoM;
    const caution = Number.isFinite(distance) && distance <= 20;
    text("[data-distance]", format(distance));
    field("distance", format(distance));
    const obstacle = Number.isFinite(distance) ? (caution ? "Por proa · Precaución" : "Por proa · Fuera del umbral") : "Sin lectura";
    text("[data-obstacle-detail]", obstacle);
    field("obstacleDetail", obstacle);
    text("[data-alert-title]", Number.isFinite(distance) ? "Objeto a " + format(distance) + " m por proa" : "Sin lectura de distancia");
    text("[data-alert-detail]", Number.isFinite(distance) ? "Umbral de aviso: 20 m" : "Esperando el sensor frontal");
    const proximity = document.getElementById("proximity");
    if (proximity) proximity.classList.toggle("caution", caution);
    for (const alert of document.querySelectorAll("[data-alert]")) {
      alert.classList.toggle("caution", caution);
      alert.classList.toggle("offline", !connected);
    }
    field("tankLabel", "Nivel del tanque");
    const hasPercent = Number.isFinite(reading.nivelTanquePct);
    const hasDistance = Number.isFinite(reading.distanciaTanqueCm);
    field("tank", format(hasPercent ? reading.nivelTanquePct : reading.distanciaTanqueCm));
    field("tankUnit", hasPercent ? "%" : hasDistance ? "cm" : "");
    field("tankSource", hasPercent ? "Sensor óptico" : hasDistance ? "Distancia · Sin calibrar" : "Sin lectura del sensor");
    const state = snapshot.actuadores;
    text("[data-propulsion]", state ? (state.disponible ? "Actuadores disponibles" : "Control no disponible") : "Sin estado de motores");
    text("[data-navigation-mode]", "Telemetría");
    for (const row of document.querySelectorAll("[data-motor]")) {
      const value = row.dataset.motor === "left" ? state?.izquierdoPct : state?.derechoPct;
      const label = !state ? "Sin confirmación" : !state.disponible ? "No disponible" : value === 0 ? "En reposo" : "En marcha · " + format(value) + "%";
      const element = row.querySelector(".motor-state");
      if (element.textContent !== label) element.textContent = label;
      element.classList.toggle("running", Boolean(state?.disponible && value !== 0));
    }
    for (const element of document.querySelectorAll(".motor-action, #stop-boat, #toggle-link")) element.disabled = true;
    const simulatedLink = document.getElementById("toggle-link");
    if (simulatedLink) simulatedLink.hidden = true;
    for (const stick of document.querySelectorAll(".joystick")) stick.setAttribute("aria-disabled", "true");
    text("#command-status, #helm-instructions", "Conecta los controles para maniobrar.");
    text("#command-state, #movement-label", "Telemetría");
    text("#command-detail", "Estado recibido de la ESP32");
    for (const indicator of document.querySelectorAll("[data-system-dot]")) {
      const label = indicator.parentElement.textContent;
      const available = label.includes("GPS") ? fix : label.includes("Propulsión") ? Boolean(state) : snapshot.conectado;
      indicator.classList.toggle("offline", !available);
    }
    text("#last-update", snapshot.recibidoEn ? "Último mensaje · " + new Date(snapshot.recibidoEn).toLocaleTimeString("es-MX") : "Esperando telemetría");
    const clock = document.getElementById("clock");
    if (clock) clock.textContent = new Date().toLocaleTimeString("es-MX");
    window.NautilusControl?.render(snapshot);
  }

  window.NautilusTelemetry = { render };
  const endpoint = new URL("/ws/telemetria", window.location.href);
  endpoint.protocol = endpoint.protocol === "https:" ? "wss:" : "ws:";
  let lastSnapshot = { modo: "esp32", dispositivo: "nautilus-01", conectado: false, dispositivoConectado: false, lectura: null };
  let reconnectTimer;
  let activeSocket;
  window.NautilusTelemetry.sendControl = (message) => {
    if (!activeSocket || activeSocket.readyState !== WebSocket.OPEN) return false;
    activeSocket.send(JSON.stringify(message));
    return true;
  };

  function present(snapshot, fuente) {
    lastSnapshot = snapshot;
    window.dispatchEvent(new CustomEvent("nautilus:telemetry", { detail: { ...snapshot, fuente } }));
  }

  function connectTelemetry() {
    const socket = new WebSocket(endpoint);
    activeSocket = socket;
    socket.addEventListener("message", (event) => {
      let snapshot;
      try {
        snapshot = JSON.parse(event.data);
      } catch {
        return;
      }
      if (snapshot.type === "control-session" || snapshot.type === "control-result") {
        window.dispatchEvent(new CustomEvent("nautilus:control", { detail: snapshot }));
        return;
      }
      if (!snapshot.modo) return;
      const source = snapshot.conectado ? (snapshot.lectura ? "MQTT" : "Esperando lectura MQTT") : "Esperando broker MQTT";
      present(snapshot, source);
    });
    socket.addEventListener("close", () => {
      present({ ...lastSnapshot, conectado: false, dispositivoConectado: false, lectura: null, actuadores: null }, "Servidor desconectado");
      clearTimeout(reconnectTimer);
      reconnectTimer = setTimeout(connectTelemetry, 1500);
    });
  }

  present(lastSnapshot, "Conectando al servidor");
  connectTelemetry();
})();
