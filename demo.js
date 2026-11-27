"use strict";

const element = (id) => document.getElementById(id);
const stages = ["Receber imagem", "Anonimizar", "Enfileirar", "Detectar e auditar"];
const metricNames = ["mAP50", "mAP50–95", "Precisão", "Recall"];
const note = [
  "Precisão média na sobreposição mínima de 50% entre caixa e anotação.",
  "Média da precisão em limiares de sobreposição entre 50% e 95%.",
  "Proporção das detecções avaliadas que correspondem a uma anotação.",
  "Proporção das anotações encontradas pelo modelo no ponto reportado.",
];
const decimals = new Intl.NumberFormat("pt-BR", {minimumFractionDigits: 3, maximumFractionDigits: 3});
const signed = new Intl.NumberFormat("pt-BR", {minimumFractionDigits: 3, maximumFractionDigits: 3, signDisplay: "exceptZero"});
const sleep = (ms) => new Promise((resolve) => setTimeout(resolve, ms));

function polygon(ctx, points, fill) {
  ctx.beginPath();
  points.forEach(([x, y], i) => i ? ctx.lineTo(x, y) : ctx.moveTo(x, y));
  ctx.closePath();
  ctx.fillStyle = fill;
  ctx.fill();
}

function drawRoad(id, masked, detections = [], photo = null) {
  const canvas = element("road");
  canvas.width = photo ? photo.naturalWidth : 640;
  canvas.height = photo ? photo.naturalHeight : 340;
  canvas.setAttribute("aria-label", photo ? "Foto de rodovia do conjunto BrazilDNIT" : "Ilustração sintética da rodovia");
  const ctx = canvas.getContext("2d");
  if (photo) {
    ctx.drawImage(photo, 0, 0);
    drawBoxes(ctx, detections);
    return;
  }
  const sky = ctx.createLinearGradient(0, 0, 0, 130);
  sky.addColorStop(0, "#496c76");
  sky.addColorStop(1, "#b3beb0");
  ctx.fillStyle = sky;
  ctx.fillRect(0, 0, 640, 340);
  polygon(ctx, [[0,115],[100,56],[174,109],[245,75],[327,126],[420,68],[520,115],[640,69],[640,340],[0,340]], "#496451");
  polygon(ctx, [[0,130],[323,113],[640,128],[640,340],[0,340]], "#56674c");
  polygon(ctx, [[294,119],[354,119],[640,340],[0,340]], "#303638");
  polygon(ctx, [[295,120],[298,120],[44,340],[27,340]], "#c6c7b8");
  polygon(ctx, [[349,120],[352,120],[616,340],[599,340]], "#c6c7b8");
  [[151,155,3],[178,186,5],[223,240,8],[302,332,12]].forEach(([y,end,w]) =>
    polygon(ctx, [[323-w,y],[323+w,y],[323+w*1.3,end],[323-w*1.3,end]], "#d2b06a")
  );
  if (id === "buraco") {
    polygon(ctx, [[268,270],[284,238],[326,222],[380,230],[394,259],[361,271],[344,285],[294,280]], "#635648");
    polygon(ctx, [[278,266],[295,242],[329,230],[373,239],[384,254],[350,272],[309,275]], "#151819");
  }
  if (id !== "controle") {
    polygon(ctx, [[369,139],[378,123],[438,123],[452,139],[457,171],[365,171]], "#c4ccc8");
    polygon(ctx, [[380,126],[435,126],[443,139],[374,139]], "#455b62");
    ctx.fillStyle = "#bf5c48";
    ctx.fillRect(371,145,13,5); ctx.fillRect(438,145,13,5);
    ctx.fillStyle = masked ? "#11191a" : "#e5e8de";
    ctx.fillRect(394,151,35,13);
    if (!masked) {
      ctx.fillStyle = "#202a2a";ctx.font = "8px monospace";ctx.fillText("DEMO",400,161);
    }
  }
  drawBoxes(ctx, detections);
}

function drawBoxes(ctx, detections) {
  for (const detection of detections) {
    const [x1,y1,x2,y2] = detection.bbox;
    const label = `Buraco · ${(detection.confidence*100).toLocaleString("pt-BR",{maximumFractionDigits:1})}%`;
    ctx.font = "bold 17px system-ui";
    const labelWidth = ctx.measureText(label).width + 14;
    const labelTop = Math.max(0,y1-26);
    ctx.strokeStyle = "#91f3d6";ctx.lineWidth = 3;
    ctx.strokeRect(x1,y1,x2-x1,y2-y1);
    ctx.fillStyle = "#91f3d6";ctx.fillRect(x1,labelTop,labelWidth,26);
    ctx.fillStyle = "#101719";
    ctx.fillText(label,x1+7,labelTop+19);
  }
}

function listStages(active = -1, failed = false) {
  const items = stages.map((text, i) => {
    const li = document.createElement("li");
    li.textContent = text;
    if (i < active) li.dataset.state = "done";
    if (i === active) {
      li.dataset.state = failed ? "failed" : "active";
      if (failed) li.textContent += " · falhou";
    }
    return li;
  });
  element("stages").replaceChildren(...items);
}

function setupScenarios(scenarios, photo) {
  const select = element("scenario");
  const run = element("run");
  for (const [id, scenario] of Object.entries(scenarios)) select.add(new Option(scenario.name, id));
  function reset() {
    element("description").textContent = scenarios[select.value].description;
    const recorded = Boolean(scenarios[select.value].image);
    element("scene-source").textContent = recorded ? "BrazilDNIT v4 · CC BY 4.0" : "Imagem sintética";
    element("scene-state").textContent = "Entrada";
    element("status").textContent = "Pronto para simular.";
    element("payload").textContent = "Execute um cenário para consultar o resultado.";
    listStages();
    drawRoad(select.value, false, [], recorded ? photo : null);
  }
  select.addEventListener("change", reset);
  run.addEventListener("click", async () => {
    const id = select.value;
    const scenario = scenarios[id];
    const recorded = Boolean(scenario.image);
    const instant = matchMedia("(prefers-reduced-motion: reduce)").matches;
    reset();
    run.disabled = select.disabled = true;
    try {
      for (let i = 0; i < stages.length; i++) {
        listStages(i);
        element("status").textContent = stages[i] + "…";
        if (!instant) await sleep(350);
        if (i === 1 && id === "falha") {
          listStages(i, true);
          element("scene-state").textContent = "Entrada rejeitada";
          element("status").textContent = "HTTP 503 simulado · imagem rejeitada antes da fila.";
          element("payload").textContent = JSON.stringify({ mode:"simulated", http_status:503, detail:"Anonimização indisponível", queued:false }, null, 2);
          return;
        }
        if (i === 1 && !recorded) {
          drawRoad(id, Boolean(scenario.plates));
          element("scene-state").textContent = "Versão anonimizada";
        }
      }
      listStages(stages.length);
      drawRoad(id, Boolean(scenario.plates), scenario.detections, recorded ? photo : null);
      element("scene-state").textContent = recorded ? "Resultado registrado" : "Resultado simulado";
      element("status").textContent = recorded ? "Concluído · 1 detecção registrada pelo baseline."
        : scenario.detections.length ? "Concluído · 1 detecção simulada." : "Concluído · nenhuma detecção.";
      element("payload").textContent = JSON.stringify({
        mode:"simulated_flow", accepted_http_status:202, status:"finished",
        result_source: recorded ? "recorded_baseline" : "synthetic_fixture",
        result:{ image_width:scenario.image_width || 640, image_height:scenario.image_height || 340, detections:scenario.detections },
        audit: recorded ? {dataset:"BrazilDNIT v4",sample:"916335_RS_290_290RS294095_15126",confidence_threshold:0.25,stored:false}
          : {plates_masked:scenario.plates,payload:"synthetic-fixture",stored:false}
      }, null, 2);
    } finally {
      run.disabled = select.disabled = false;
    }
  });
  reset();
  run.disabled = false;
}

function barGroup(title, base, track, max, format) {
  const group = document.createElement("section");
  group.className = "chart-group";
  const heading = document.createElement("strong");
  heading.textContent = title;
  group.append(heading);
  for (const [label, value, color] of [["Baseline",base,"base"], ["Track BR",track,"track"]]) {
    const row = document.createElement("div");
    row.className = "chart-row";
    const bar = document.createElement("div");
    const fill = document.createElement("div");
    const number = document.createElement("span");
    bar.className = "bar";
    bar.setAttribute("aria-hidden","true");
    fill.className = "bar-fill " + color;
    fill.style.width = `${100*value/max}%`;
    number.className = "value";
    number.textContent = format(value);
    bar.append(fill);
    row.append(label, bar, number);
    group.append(row);
  }
  return group;
}

function setupCharts(data) {
  const choices = metricNames.map((name, i) => {
    const button = document.createElement("button");
    button.textContent = name;
    button.onclick = () => render(i);
    return button;
  });
  function render(metric) {
    choices.forEach((button, index) => button.setAttribute("aria-pressed", index === metric));
    element("metric-note").textContent = note[metric];
    element("chart").replaceChildren(...data.metrics.map(({name,baseline,track}) =>
      barGroup(name, baseline[metric], track[metric], 1, (n) => decimals.format(n))));
    element("metric-table").replaceChildren(...data.metrics.map(({name,baseline,track}) => {
      const row = document.createElement("tr");
      const values = [name, decimals.format(baseline[metric]), decimals.format(track[metric]),
        signed.format(track[metric]-baseline[metric])];
      values.forEach((value, i) => {
        const cell = document.createElement(i === 0 ? "th" : "td");
        if (i === 0) cell.scope = "row";
        cell.textContent = value;
        row.append(cell);
      });
      return row;
    }));
  }
  element("metric-switch").replaceChildren(...choices);
  render(0);

  const source = element("operating-source");
  data.operating.forEach((row,i) => source.add(new Option(row.name,i)));
  const scale = Math.max(...data.operating.flatMap(({baseline,track}) => [...baseline.slice(0,3),...track.slice(0,3)]));
  function operating() {
    const {baseline,track} = data.operating[Number(source.value)];
    element("operating-chart").replaceChildren(...["Verdadeiros positivos","Falsos positivos","Falsos negativos","F1"].map(
      (label, i) => barGroup(label, baseline[i], track[i], i === 3 ? 1 : scale, i === 3
        ? (n) => decimals.format(n) : String)
    ));
  }
  source.addEventListener("change", operating);
  operating();
}

fetch("demo-data.json")
  .then((response) => {
    if (!response.ok) throw new Error("Não foi possível obter os dados da demonstração.");
    return response.json();
  })
  .then(async (data) => {
    setupCharts(data);
    const photo = new Image();
    photo.src = data.scenarios.brazildnit.image;
    try {
      await photo.decode();
    } catch {
      delete data.scenarios.brazildnit;
      element("availability").hidden = false;
      setupScenarios(data.scenarios, null);
      return;
    }
    setupScenarios(data.scenarios, photo);
  })
  .catch(() => {
    element("status").textContent = "Abra a demonstração pelo GitHub Pages ou pelo servidor local descrito no README.";
  });
