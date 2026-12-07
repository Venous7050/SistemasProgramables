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
// Archivo: interfaz/Servidor/server.js

import { readFile } from "node:fs/promises";
import { createServer, request as httpRequest } from "node:http";
import { connect } from "mqtt";
import { WebSocket, WebSocketServer } from "ws";
import { Telemetry } from "./telemetry.js";
import { listenFirebaseGps, getFirebaseDatabase } from "./firebase.js";
import { DashboardStore, receiveDecision } from "./dashboard-store.js";
import { ControlBridge } from "./control-bridge.js";
import { randomUUID } from "node:crypto";
import { VirtualTelemetry } from "./telemetria-simulada.js";
let dashboardStore;

const host = process.env.NAUTILUS_HTTP_HOST || "127.0.0.1";
const port = Number(process.env.NAUTILUS_HTTP_PORT || 8081);
const brokerUrl = process.env.NAUTILUS_MQTT_URL || "mqtt://127.0.0.1:1883";
const topic = process.env.NAUTILUS_MQTT_TOPIC || "nautilus/pruebas/telemetria";
const deviceId = process.env.NAUTILUS_DEVICE_ID || "nautilus-01";
const telemetry = new Telemetry(deviceId);
// Telemetría de simulación, totalmente separada de los estados físicos.
const virtualTelemetry = new VirtualTelemetry(deviceId);
const topics = [telemetry.prefix + "#"];
// Mantener la prueba anterior cuando se solicita explícitamente su tema.
const legacyMode = Boolean(process.env.NAUTILUS_MQTT_TOPIC);
if (legacyMode) topics.push(topic);
const socketPath = "/ws/telemetria";
// Cámara procesada localmente por Python; el navegador consume la MISMA URL web.
// Jamás conecta este proxy con el bus de control ni con los actuadores.
const visionHost = "127.0.0.1";
const visionPort = Number(process.env.NAUTILUS_VISION_PORT || 8090);
function proxyVision(path, response) {
  const upstream = httpRequest({ hostname: visionHost, port: visionPort, path,
    method: "GET", timeout: 5000 }, upstreamResponse => {
    const status = upstreamResponse.statusCode || 502;
    response.writeHead(status, {
      "Content-Type": upstreamResponse.headers["content-type"] || "text/plain; charset=utf-8",
      "Cache-Control": "no-store",
      "X-Content-Type-Options": "nosniff"
    });
    upstreamResponse.pipe(response);
  });
  upstream.on("timeout", () => upstream.destroy(new Error("Tiempo de espera de visión")));
  upstream.on("error", () => {
    if (!response.headersSent) response.writeHead(503, { "Content-Type": "text/plain; charset=utf-8", "Cache-Control": "no-store" });
    if (!response.destroyed) response.end("Visión artificial no disponible");
  });
  response.on("close", () => upstream.destroy());
  upstream.end();
}


const routes = new Map([["/telemetria.js", new URL("./telemetria.js", import.meta.url)], ["/control.js", new URL("./control.js", import.meta.url)], ["/control.css", new URL("./control.css", import.meta.url)]]);
for (const name of ["dashboard.js", "dashboard.css", "vision.css", "vision.js", "actuadores-sim.css", "actuadores-sim.js"]) routes.set("/Servidor/" + name, new URL("./" + name, import.meta.url));
for (const view of ["PC", "Movil"]) {
  const assets = ["index.html", "styles.css", "app.js", "faro-demo.png"];
  for (const asset of assets) {
    const file = new URL("../" + view + "/" + asset, import.meta.url);
    routes.set("/" + view + "/" + asset, file);
    if (asset === "index.html") routes.set("/" + view + "/", file);
  }
}
const contentTypes = {
  html: "text/html; charset=utf-8",
  css: "text/css; charset=utf-8",
  js: "text/javascript; charset=utf-8",
  png: "image/png"
};

const server = createServer(async (request, response) => {
  if (request.method === "POST" && request.url === "/api/ia/decisiones") {
    receiveDecision(request, response, dashboardStore, process.env.NAUTILUS_IA_TOKEN).catch(() => {
      if (!response.headersSent) response.writeHead(400).end("Solicitud interrumpida");
    });
    return;
  }
  if (request.method !== "GET" && request.method !== "HEAD") {
    response.writeHead(405, { Allow: "GET, HEAD" }).end();
    return;
  }
  const path = request.url.split("?")[0];
  if (path === "/api/simulacion/actuadores") {
    response.writeHead(200, { "Content-Type": "application/json; charset=utf-8",
      "Cache-Control": "no-store", "X-Content-Type-Options": "nosniff" });
    response.end(request.method === "HEAD" ? undefined : JSON.stringify(virtualTelemetry.snapshot(brokerReady)));
    return;
  }
  if (path === "/api/vision/stream" || path === "/api/vision/status") {
    if (request.method === "HEAD") { response.writeHead(405, {Allow: "GET"}).end(); return; }
    proxyVision(path === "/api/vision/stream" ? "/stream" : "/status", response);
    return;
  }

  if (path === "/" || path === "/PC" || path === "/Movil") {
    response.writeHead(302, { Location: path === "/" ? "/PC/" : path + "/" }).end();
    return;
  }

  const file = routes.get(path);
  if (!file) {
    response.writeHead(404).end("Página no encontrada");
    return;
  }
  const extension = file.pathname.split(".").at(-1);
  try {
    let body = await readFile(file);
    if (extension === "html") {
      body = body.toString("utf8").replace("</head>", '  <link rel="stylesheet" href="/control.css">\n  <script src="/telemetria.js" defer></script>\n  <script src="/control.js" defer></script>\n</head>');
    }
    response.writeHead(200, {
      "Content-Type": contentTypes[extension],
      "Cache-Control": "no-cache"
    });
    response.end(request.method === "HEAD" ? undefined : body);
  } catch (error) {
    console.error("Error sirviendo " + path, error.message);
    response.writeHead(500).end("No se pudo cargar el archivo");
  }
});

let brokerReady = false;
let lastReading = null;
let firebase = { conectado: false, gps: null };
const sockets = new WebSocketServer({
  server,
  path: socketPath,
  maxPayload: 1024,
  verifyClient: ({ origin, req }) => !origin || origin === "http://" + req.headers.host
});

function snapshot() {
  const dashboard = dashboardStore?.state || { estado: "conectando", historial: [], decisiones: [] };
  if (legacyMode) return JSON.stringify({ modo: "prueba", conectado: brokerReady, lectura: lastReading, dashboard });
  return JSON.stringify({ ...telemetry.snapshot(brokerReady), firebase, dashboard, control: bridge.snapshot() });
}

let previousSnapshot;
function broadcast() {
  const message = snapshot();
  if (message === previousSnapshot) return;
  previousSnapshot = message;
  for (const socket of sockets.clients) {
    if (socket.readyState === WebSocket.OPEN) socket.send(message);
  }
}

const bridge = new ControlBridge({
  independent: process.env.NAUTILUS_MOTOR_INDEPENDENT_PWM === "true",
  getSnapshot: () => legacyMode ? { modo: "prueba", conectado: false } : { ...telemetry.snapshot(brokerReady) },
  publish: (actuator, payload, callback) => {
    if (!brokerReady || !mqtt?.connected) throw new Error("Broker desconectado");
    mqtt.publish(telemetry.prefix + "command/" + actuator, JSON.stringify(payload), { qos: 1, retain: false }, callback);
  },
  notify: (client, message) => { if (client.socket.readyState === WebSocket.OPEN) client.socket.send(JSON.stringify(message)); },
  changed: broadcast
});

sockets.on("connection", (socket, request) => {
  const client = { id: randomUUID(), socket, allowed: request.headers.origin === "http://" + request.headers.host };
  socket.on("error", (error) => console.error("Error WebSocket", error.message));
  socket.on("message", (data, binary) => {
    if (binary) return socket.close(1008, "Formato inválido");
    let message;
    try { message = JSON.parse(data.toString()); } catch { return socket.close(1008, "JSON inválido"); }
    bridge.handle(client, message);
  });
  socket.on("close", () => { bridge.close(client); });
  socket.send(JSON.stringify({ type: "control-session", clientId: client.id }));
  socket.send(snapshot());
});

const telemetryFields = {
  escoraDeg: [-180, 180],
  cabeceoDeg: [-90, 90],
  velocidadKn: [0, Infinity]
};

function parseReading(payload) {
  if (payload.length > 4096) return null;
  let raw;
  try {
    raw = JSON.parse(payload.toString("utf8"));
  } catch {
    return null;
  }
  if (!raw || typeof raw !== "object" || Array.isArray(raw)) return null;

  const reading = {};
  let recognized = false;
  for (const [field, [min, max]] of Object.entries(telemetryFields)) {
    const value = Object.hasOwn(raw, field) ? raw[field] : null;
    if (value !== null && (!Number.isFinite(value) || value < min || value > max)) return null;
    if (Object.hasOwn(raw, field)) recognized = true;
    reading[field] = value;
  }
  return recognized ? reading : null;
}

let mqtt;
let reconnectTimer;
let stopping = false;
function startMqtt() {
const client = connect(brokerUrl, {
  username: process.env.NAUTILUS_MQTT_USER,
  password: process.env.NAUTILUS_MQTT_PASSWORD,
  reconnectPeriod: 0,
  connectTimeout: 4000,
  resubscribe: false,
  clean: true,
  queueQoSZero: false
});
mqtt = client;
client.on("connect", () => {
  client.subscribe([...topics, virtualTelemetry.topic], { qos: 0 }, (error, granted) => {
    if (error || ![...topics, virtualTelemetry.topic].every((topic) => granted?.some((entry) => entry.topic === topic && entry.qos <= 2))) {
      console.error("No se pudo suscribir a los temas del dispositivo", error?.message || "");
      return;
    }
    brokerReady = client.connected;
    console.log("MQTT suscrito a " + topics.join(", "));
    broadcast();
  });
});
client.on("message", (receivedTopic, payload, packet) => {
  // Solo lectura de estados virtuales; nunca retransmite órdenes al firmware.
  if (receivedTopic === virtualTelemetry.topic) {
    virtualTelemetry.accept(receivedTopic, payload, {retain: packet.retain});
    return;
  }
  if (!legacyMode) {
    if (receivedTopic === telemetry.prefix + "ack") bridge.acceptAck(receivedTopic, payload, packet.retain);
    const accepted = telemetry.accept(receivedTopic, payload, packet.retain);
    if (accepted) broadcast();
    return;
  }
  if (receivedTopic !== topic) return;
  const reading = parseReading(payload);
  if (!reading) {
    console.warn("Lectura MQTT inválida en " + topic);
    return;
  }
  lastReading = reading;
  broadcast();
});
client.on("close", () => {
  brokerReady = false;
  bridge.disconnected();
  telemetry.sources.clear();
  telemetry.actuators = null;
  telemetry.receivedAt = null;
  telemetry.statusConfirmed = false;
  console.log("Conexión al broker interrumpida");
  broadcast();
  // Descartar también órdenes QoS1 sin confirmar: jamás repetir movimiento
  // en una sesión MQTT nueva después de una pérdida de conexión.
  client.end(true);
  clearTimeout(reconnectTimer);
  if (!stopping) reconnectTimer = setTimeout(startMqtt, 2000);
});
client.on("error", (error) => console.error("Error MQTT", error.message));
}
startMqtt();

sockets.on("error", (error) => {
  console.error("Error iniciando el servidor", error.message);
  sockets.close();
  stopping = true;
  clearTimeout(reconnectTimer);
  mqtt?.end(true);
  process.exitCode = 1;
});
server.listen(port, host, () => {
  const url = "http://" + host + ":" + server.address().port;
  console.log("MAREA PC: " + url + "/PC/");
  console.log("MAREA móvil: " + url + "/Movil/");
  console.log("Esperando telemetría en " + topics.join(", "));
});
// Actualizar también al caducar una fuente que dejó de publicar.
const freshnessTimer = setInterval(() => {
  if (!legacyMode) dashboardStore?.recordTelemetry(telemetry.snapshot(brokerReady));
  broadcast();
}, 1000);
freshnessTimer.unref();
const controlTimer = setInterval(() => { bridge.tick(); }, 100);
controlTimer.unref();
function shutdown() {
  if (stopping) return;
  stopping = true;
  clearTimeout(reconnectTimer);
  clearInterval(controlTimer);
  bridge.release("server_stopped");
  for (const socket of sockets.clients) socket.close(1001, "Servidor detenido");
  server.close();
  mqtt?.end(false);
  setTimeout(() => process.exit(0), 1000).unref();
}
process.once("SIGINT", shutdown);
process.once("SIGTERM", shutdown);
listenFirebaseGps((state) => {
  firebase = state;
  broadcast();
}).catch((error) => console.error("No se pudo iniciar Firebase:", error.message));
getFirebaseDatabase().then(database => {
  dashboardStore = new DashboardStore(database, broadcast);
  dashboardStore.start();
  broadcast();
}).catch(() => console.error("No se pudo iniciar el historial de Firebase"));
