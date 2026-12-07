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
// Archivo: interfaz/Servidor/actuadores-sim.js

// Monitor SOLO LECTURA de actuadores virtuales. Sin controles ni publicación MQTT.
(() => {
  const card = document.getElementById("sim-actuadores");
  if (!card) return;
  const find = (id) => document.getElementById(id);
  const status = find("sim-act-estado"), left = find("sim-act-izquierdo"), right = find("sim-act-derecho");
  const pump = find("sim-act-bomba"), servo = find("sim-act-servo"), action = find("sim-act-accion"), info = find("sim-act-info");
  function unavailable(brokerConnected) {
    status.textContent = brokerConnected ? "Sin datos recientes" : "Broker desconectado";
    status.classList.remove("online");
    left.textContent = "—"; right.textContent = "—"; pump.textContent = "—"; servo.textContent = "—";
    action.textContent = "Sin telemetría vigente";
    info.textContent = "Estado desconocido; nunca asumir que los actuadores físicos están detenidos.";
  }
  async function refresh() {
    try {
      const res = await fetch("/api/simulacion/actuadores", {cache:"no-store",signal:AbortSignal.timeout(1800)});
      if (!res.ok) throw new Error("Sin servicio");
      const data = await res.json();
      if (!data.simulacion || data.hardware !== false || !data.actualizado || !data.estado) {
        unavailable(Boolean(data.mqttConectado)); return;
      }
      const v = data.estado;
      status.textContent = "Simulación conectada"; status.classList.add("online");
      left.textContent = `${v.motor_izquierdo}%`; right.textContent = `${v.motor_derecho}%`;
      pump.textContent = v.bomba_encendida ? "Activada (virtual)" : "Apagada";
      servo.textContent = v.servo_abierto ? "Abierto (virtual)" : "Cerrado";
      action.textContent = `Última acción: ${v.accion}`;
      info.textContent = `${v.motivo} · mensaje hace ${Math.round(data.edadMs / 100)/10}s · SIN control físico`;
    } catch { unavailable(false); }
  }
  refresh(); setInterval(refresh, 900);
})();
