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
// Archivo: interfaz/PC/map.js

const harborLand = [
  [-1150, -850], [1000, -850], [1000, 730], [350, 730], [350, 335],
  [261, 246], [261, 128], [298, 104], [298, -57], [219, -57],
  [219, 38], [192, 38], [192, -112], [129, -174], [50, -174],
  [50, -113], [13, -113], [13, -200], [-86, -200], [-86, -132],
  [-114, -132], [-114, -184], [-191, -184], [-322, -92], [-460, -120],
  [-610, -200], [-1150, -220]
];

const harborRoads = [
  [[-460, -150], [-323, -126], [-204, -215], [152, -215], [229, -141], [338, -113], [353, 177], [470, 300]],
  [[-425, -222], [-322, -191], [-215, -264], [178, -264], [255, -188], [380, -155], [406, 159], [522, 273]],
  [[-360, -345], [-275, -258], [-188, -176]],
  [[-245, -364], [-199, -261], [-154, -216]],
  [[-144, -370], [-121, -269], [-106, -198]],
  [[-40, -356], [-50, -264], [-37, -203]],
  [[64, -354], [38, -264], [63, -214], [116, -174]],
  [[183, -346], [156, -264], [178, -187]],
  [[307, -284], [270, -214], [234, -164]],
  [[424, -242], [374, -162], [312, -83]],
  [[467, -75], [391, -27], [335, -23]],
  [[508, 36], [400, 66], [311, 65]],
  [[517, 136], [405, 159], [288, 163]],
  [[540, 226], [455, 224], [313, 275]]
];

function tracePoints(context, points) {
  const [first, ...rest] = points;
  context.beginPath();
  context.moveTo(...first);
  for (const point of rest) context.lineTo(...point);
}

function drawHarborMap(canvas, boat, zoom) {
  const { clientWidth: width, clientHeight: height } = canvas;
  if (!width || !height) return;

  const density = Math.min(window.devicePixelRatio || 1, 2);
  const pixelsWide = Math.round(width * density);
  const pixelsHigh = Math.round(height * density);
  if (canvas.width !== pixelsWide || canvas.height !== pixelsHigh) {
    canvas.width = pixelsWide;
    canvas.height = pixelsHigh;
  }

  const context = canvas.getContext("2d");
  if (!context) return;

  context.setTransform(density, 0, 0, density, 0, 0);
  const water = context.createLinearGradient(0, height, width, 0);
  water.addColorStop(0, "#0b2332");
  water.addColorStop(1, "#133746");
  context.fillStyle = water;
  context.fillRect(0, 0, width, height);

  const scale = Math.max(width / 810, height / 590) * zoom;
  const centerX = width * .51;
  const centerY = height * .56;
  const project = (x, y) => [centerX + (x - boat.x) * scale, centerY + (y - boat.y) * scale];
  const left = boat.x - centerX / scale;
  const right = left + width / scale;
  const top = boat.y - centerY / scale;
  const bottom = top + height / scale;

  context.save();
  context.translate(centerX - boat.x * scale, centerY - boat.y * scale);
  context.scale(scale, scale);
  context.strokeStyle = "#9ac5d51e";
  context.lineWidth = 1 / scale;
  context.beginPath();
  for (let x = Math.floor(left / 64) * 64; x <= right; x += 64) {
    context.moveTo(x, top);
    context.lineTo(x, bottom);
  }
  for (let y = Math.floor(top / 64) * 64; y <= bottom; y += 64) {
    context.moveTo(left, y);
    context.lineTo(right, y);
  }
  context.stroke();

  tracePoints(context, harborLand);
  context.closePath();
  context.fillStyle = "#25373e";
  context.fill();
  context.strokeStyle = "#799292";
  context.lineWidth = 1.2 / scale;
  context.stroke();
  context.save();
  context.clip();
  context.lineJoin = "round";
  for (const road of harborRoads) {
    tracePoints(context, road);
    context.strokeStyle = "#16272e";
    context.lineWidth = 12;
    context.stroke();
    context.strokeStyle = "#536263";
    context.lineWidth = 6;
    context.stroke();
  }
  context.restore();

  context.strokeStyle = "#425864";
  context.lineWidth = 2;
  for (const pier of [
    [[-62, -199], [-62, -140]], [[-38, -199], [-38, -155]], [[-14, -199], [-14, -147]],
    [[146, -158], [146, -80]], [[163, -142], [163, -65]], [[179, -126], [179, -68]],
    [[262, 137], [215, 137]], [[262, 164], [215, 164]], [[262, 191], [215, 191]]
  ]) {
    tracePoints(context, pier);
    context.stroke();
  }
  context.restore();

  context.font = "600 11px 'Segoe UI', sans-serif";
  context.fillStyle = "#abbfc5";
  context.fillText("MOLL DE LA FUSTA", ...project(-170, -237));
  context.fillText("BARCELONETA", ...project(239, -127));
  context.font = "italic 500 14px 'Segoe UI', sans-serif";
  context.fillStyle = "#7fa6b5";
  context.fillText("Port Vell", ...project(-183, 125));

  const trail = [...boat.trail, [boat.x, boat.y]].map(([x, y]) => project(x, y));
  tracePoints(context, trail);
  context.setLineDash([5, 6]);
  context.lineWidth = 2;
  context.strokeStyle = "#66dcc2ba";
  context.stroke();
  context.setLineDash([]);

  const obstacleDistance = Math.hypot(boat.obstacleX - boat.x, boat.obstacleY - boat.y);
  if (obstacleDistance < 80) {
    const [x, y] = project(boat.obstacleX, boat.obstacleY);
    context.beginPath();
    context.arc(x, y, 5, 0, Math.PI * 2);
    context.fillStyle = "#f7c264";
    context.fill();
    context.strokeStyle = "#102c39";
    context.lineWidth = 2;
    context.stroke();
  }

  context.beginPath();
  context.arc(centerX, centerY, 22, 0, Math.PI * 2);
  context.strokeStyle = "#66dcc25c";
  context.lineWidth = 1;
  context.stroke();
  context.fillStyle = "#66dcc221";
  context.fill();

  context.save();
  context.translate(centerX, centerY);
  context.rotate(boat.heading * Math.PI / 180);
  tracePoints(context, [[0, -12], [8, 8], [0, 5], [-8, 8]]);
  context.closePath();
  context.fillStyle = "#78ecd1";
  context.fill();
  context.strokeStyle = "#112d37";
  context.lineWidth = 1.5;
  context.stroke();
  context.restore();

  const name = "Nautilus";
  context.font = "650 12px 'Segoe UI', sans-serif";
  const labelWidth = context.measureText(name).width + 18;
  context.beginPath();
  context.roundRect(centerX - labelWidth / 2, centerY + 27, labelWidth, 22, 5);
  context.fillStyle = "#0b1823";
  context.fill();
  context.fillStyle = "#defff7";
  context.textAlign = "center";
  context.fillText(name, centerX, centerY + 42);
  context.textAlign = "start";

  context.font = "700 10px 'Segoe UI', sans-serif";
  context.fillStyle = "#d3e7ee";
  context.textAlign = "center";
  context.fillText("N", width - 26, 18);
  tracePoints(context, [[width - 26, 23], [width - 22, 37], [width - 26, 34], [width - 30, 37]]);
  context.closePath();
  context.fill();
  context.textAlign = "start";

  return scale;
}
