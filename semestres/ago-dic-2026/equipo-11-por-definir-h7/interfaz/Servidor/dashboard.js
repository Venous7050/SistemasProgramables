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
// Archivo: interfaz/Servidor/dashboard.js

(() => {
  const panel = document.getElementById("panel");
  if (!panel) return;
  const container = document.createElement("section");
  container.className = "history-dashboard";
  container.setAttribute("aria-label", "Historial, alertas y decisiones de inteligencia artificial");
  container.innerHTML = `
    <article class="history-card">
      <div class="history-head"><div><h2>Historial de navegación</h2><p class="history-muted">Lecturas guardadas en Firebase</p></div><span class="history-badge waiting" data-history-status>Esperando servidor</span></div>
      <div class="history-controls"><label>Medición<select data-history-metric><option value="escoraDeg">Escora · °</option><option value="cabeceoDeg">Cabeceo · °</option><option value="obstaculoM">Obstáculo · m</option><option value="nivelTanquePct">Nivel del tanque · %</option><option value="velocidadKn">Velocidad · kn</option></select></label><label>Periodo<select data-history-range><option value="0">Últimas 300 muestras</option><option value="1800000">Últimos 30 minutos</option><option value="86400000">Últimas 24 horas</option></select></label></div>
      <p class="history-stat" data-history-last>—</p><p class="history-muted" data-history-caption>Esperando lecturas guardadas</p>
      <div class="history-plot" data-history-plot></div>
      <details><summary>Ver últimas 10 lecturas</summary><table><thead><tr><th>Fecha y hora</th><th>Valor</th></tr></thead><tbody data-history-table></tbody></table></details>
    </article>
    <article class="history-card"><h2>Estado y alertas</h2><p class="history-muted">Estado actual de sensores y conexiones</p><ul class="history-alerts" data-history-alerts aria-live="polite"></ul></article>
    <article class="history-card history-decisions"><div class="history-head"><div><h2>Decisiones de IA</h2><p class="history-muted">Registro de decisiones recibidas · últimas 50</p></div><span class="history-badge waiting" data-history-count>Sin registros</span></div><ol data-history-decisions></ol></article>`;
  const mobile = panel.querySelector(".panel-content");
  if (mobile) mobile.insertBefore(container, mobile.querySelector(".open-control")); else panel.append(container);
  const get = name => container.querySelector("[data-history-" + name + "]");
  const fmt = value => new Intl.NumberFormat("es-MX", { maximumFractionDigits:2 }).format(value);
  const date = value => Number.isFinite(value) ? new Date(value).toLocaleString("es-MX") : "Sin fecha";
  const units = { escoraDeg:"°", cabeceoDeg:"°", obstaculoM:"m", nivelTanquePct:"%", velocidadKn:"kn" };
  let snapshot = null;
  let previousHistory = "";
  let previousDecisions = "";
  function empty(target, message) { const p = document.createElement("p"); p.className="history-empty"; p.textContent=message; target.replaceChildren(p); }
  function chart() {
    const metric=get("metric").value, unit=units[metric], range=Number(get("range").value);
    const records=(snapshot?.dashboard?.historial || []).filter(r=>Number.isFinite(r.timestamp) && (!range || r.timestamp >= Date.now()-range)).sort((a,b)=>a.timestamp-b.timestamp);
    const valid=records.filter(r=>Number.isFinite(r.lectura?.[metric]));
    const last=valid.at(-1);
    get("last").textContent=last ? fmt(last.lectura[metric])+" "+unit : "—";
    get("caption").textContent=last ? valid.length+" muestras · última: "+date(last.timestamp) : "Todavía no hay lecturas de esta medición en el periodo elegido";
    const table=get("table"); table.replaceChildren();
    for (const record of valid.slice(-10).reverse()) {
      const row=document.createElement("tr");
      for (const value of [date(record.timestamp),fmt(record.lectura[metric])+" "+unit]) { const cell=document.createElement("td"); cell.textContent=value; row.append(cell); }
      table.append(row);
    }
    if (!last) { empty(get("plot"),"La gráfica aparecerá al guardar lecturas reales. El historial se conserva al cerrar la página."); return; }
    const values=valid.map(r=>r.lectura[metric]);
    const low=Math.min(...values),high=Math.max(...values), padding=Math.max((high-low)*.12,.5);
    const min=low-padding,max=high+padding;
    const start=records[0].timestamp,end=records.at(-1).timestamp;
    const x=t=>48+(end===start ? 245 : (t-start)/(end-start)*490), y=v=>185-(v-min)/(max-min)*160;
    const svg=document.createElementNS("http://www.w3.org/2000/svg","svg");
    svg.setAttribute("viewBox","0 0 560 225"); svg.setAttribute("role","img"); svg.setAttribute("aria-label",get("metric").selectedOptions[0].textContent+": "+valid.length+" muestras. Datos disponibles en la tabla.");
    const add=(tag,attrs,text)=>{const el=document.createElementNS(svg.namespaceURI,tag);for(const [k,v] of Object.entries(attrs))el.setAttribute(k,String(v));if(text!==undefined)el.textContent=text;svg.append(el);return el;};
    for(let i=0;i<4;i++){const v=min+(max-min)*i/3;add("line",{x1:48,y1:y(v),x2:538,y2:y(v),stroke:"#263648"});add("text",{x:40,y:y(v)+4,fill:"#9badc0","font-size":11,"text-anchor":"end"},fmt(v));}
    let path="",gap=true,lastTime=null;
    for(const r of records){const v=r.lectura?.[metric];if(!Number.isFinite(v)){gap=true;continue;}if(lastTime!==null && r.timestamp-lastTime>15000)gap=true;path+=(gap?"M":"L")+x(r.timestamp)+","+y(v)+" ";gap=false;lastTime=r.timestamp;}
    add("path",{d:path,fill:"none",stroke:"#ff904d","stroke-width":2.5,"stroke-linejoin":"round"});
    for(const r of valid){const circle=add("circle",{cx:x(r.timestamp),cy:y(r.lectura[metric]),r:2.7,fill:"#ff904d"});const title=document.createElementNS(svg.namespaceURI,"title");title.textContent=date(r.timestamp)+" · "+fmt(r.lectura[metric])+" "+unit;circle.append(title);}
    const time=t=>new Date(t).toLocaleTimeString("es-MX",{hour:"2-digit",minute:"2-digit",second:"2-digit"});
    add("text",{x:48,y:215,fill:"#9badc0","font-size":12},time(start));add("text",{x:538,y:215,fill:"#9badc0","font-size":12,"text-anchor":"end"},time(end));
    get("plot").replaceChildren(svg);
  }
  function alerts() {
    const items=[];
    const live=Boolean(snapshot?.dispositivoConectado);
    if(!live)items.push(["warning","Sin telemetría en vivo de la ESP32"]);
    if(snapshot?.dashboard?.estado!=="conectado")items.push(["warning","Firebase: "+(snapshot?.dashboard?.estado || "esperando servidor")]);
    if(snapshot?.dashboard?.errorGuardado)items.push(["critical","No se pudo guardar la última muestra"]);
    const r=snapshot?.lectura || {};
    if(live && Number.isFinite(r.obstaculoM) && r.obstaculoM<=20)items.push(["warning","Obstáculo a "+fmt(r.obstaculoM)+" m · umbral: 20 m"]);
    if(live && !Number.isFinite(r.obstaculoM))items.push(["warning","Sensor de obstáculos sin lectura vigente"]);
    if(live && (!Number.isFinite(r.escoraDeg)||!Number.isFinite(r.cabeceoDeg)))items.push(["warning","IMU sin lectura vigente"]);
    if(live && r.gpsFix!==true)items.push(["warning","GPS sin posición en vivo"]);
    if(!items.length)items.push(["","Sin alertas en los sensores supervisados"]);
    const list=get("alerts"), signature=JSON.stringify(items);
    if(list.dataset.signature===signature)return;list.dataset.signature=signature;list.replaceChildren();
    for(const [kind,message] of items){const li=document.createElement("li");li.className=kind;li.textContent=message;list.append(li);}
  }
  function decisions() {
    const records=[...(snapshot?.dashboard?.decisiones||[])].sort((a,b)=>b.timestampEvento-a.timestampEvento);
    get("count").textContent=records.length ? records.length+" registros" : "Sin registros";
    get("count").classList.toggle("waiting",!records.length);
    const list=get("decisions");list.replaceChildren();
    if(!records.length){const li=document.createElement("li");li.textContent="Todavía no se han recibido decisiones del módulo de IA.";list.append(li);return;}
    for(const r of records){const li=document.createElement("li"),head=document.createElement("div"),title=document.createElement("strong"),time=document.createElement("time"),reason=document.createElement("p"),meta=document.createElement("p");head.className="history-decision-title";title.textContent=r.accion;time.textContent=date(r.timestamp);if(Number.isFinite(r.timestamp))time.dateTime=new Date(r.timestamp).toISOString();reason.textContent=r.motivo;reason.className="history-muted";meta.className="history-muted";meta.textContent=(r.severidad||"info")+" · "+r.modelo+(Number.isFinite(r.confianza)?" · confianza "+fmt(r.confianza*100)+"%":"")+" · evento: "+date(r.timestampEvento);head.append(title,time);li.append(head,reason,meta);list.append(li);}
  }
  function render() {
    const state=snapshot?.dashboard?.estado;
    get("status").textContent=state==="conectado"?"Firebase conectado":state?"Firebase · "+state:"Esperando servidor";
    get("status").classList.toggle("waiting",state!=="conectado");
    alerts();
    const h=JSON.stringify(snapshot?.dashboard?.historial||[]),d=JSON.stringify(snapshot?.dashboard?.decisiones||[]);
    if(h!==previousHistory){previousHistory=h;chart();}if(d!==previousDecisions){previousDecisions=d;decisions();}
  }
  get("metric").addEventListener("change",chart);get("range").addEventListener("change",chart);
  window.addEventListener("nautilus:telemetry",event=>{snapshot=event.detail;if(snapshot.fuente==="Servidor desconectado")snapshot={...snapshot,dashboard:{...snapshot.dashboard,estado:"servidor desconectado"}};render();});
  render();
})();
