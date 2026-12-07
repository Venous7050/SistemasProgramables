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
// Archivo: interfaz/Servidor/vision.js

// Estado y video de SOLO MONITOREO. No usa WebSocket de control ni MQTT.
(() => {
  const img = document.getElementById("vision-live");
  if (!img) return;
  const status = document.getElementById("vision-state");
  const placeholder = document.getElementById("vision-placeholder");
  const count = document.getElementById("vision-detections");
  const confidence = document.getElementById("vision-confidence");
  const simulation = document.getElementById("vision-autonomia");
  const simAction = document.getElementById("vision-autonomia-accion");
  const simReason = document.getElementById("vision-autonomia-motivo");
  function updateSimulation(value) {
    if (!simulation) return;
    const title = simulation.querySelector("strong");
    if (!value || !value.simulacion) {
      title.textContent = "Autonomía simulada: desactivada";
      simAction.textContent = "Sin decisiones de navegación";
      simReason.textContent = "No se controla ningún actuador real.";
      return;
    }
    title.textContent = "Autonomía simulada: " + String(value.estado || "—");
    simAction.textContent = "Intención: " + String(value.accion || "—") +
      (value.objetivo_x == null ? "" : " · objetivo X: " + (Number(value.objetivo_x)*100).toFixed(1) + "%");
    simReason.textContent = String(value.motivo || "") + " · SIN órdenes a motores";
  }
  let started = false;
  let failed = false;
  function showOffline(message) {
    status.textContent = "Sin transmisión";
    status.classList.remove("online");
    placeholder.textContent = message;
    placeholder.hidden = false;
    img.classList.remove("visible");
    img.removeAttribute("src");
    started = false;
    updateSimulation(null);
  }
  img.addEventListener("load", () => {
    failed = false;
    img.classList.add("visible");
    placeholder.hidden = true;
  });
  img.addEventListener("error", () => { failed = true; showOffline("Esperando video de YOLO…"); });
  async function refresh() {
    try {
      const response = await fetch("/api/vision/status", { cache: "no-store", signal: AbortSignal.timeout(2500) });
      if (!response.ok) throw new Error("Estado no disponible");
      const data = await response.json();
      if (!data.active) { showOffline("Esperando fotogramas de Python…"); return; }
      status.textContent = "En vivo";
      status.classList.add("online");
      count.textContent = "Manchas visibles: " + data.detections;
      confidence.textContent = "Confianza máxima: " + (data.bestConfidence == null ? "—" : (data.bestConfidence * 100).toFixed(1) + "%");
      updateSimulation(data.autonomia);
      if (!started || failed) {
        started = true;
        failed = false;
        img.src = "/api/vision/stream?t=" + Date.now();
      }
    } catch {
      count.textContent = "Manchas visibles: —";
      confidence.textContent = "Confianza: —";
      showOffline("Ejecuta Python con --stream-web para conectar el video.");
    }
  }
  refresh();
  setInterval(refresh, 2500);
})();
