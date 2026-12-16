const PHASES = [
  { name: "1. Red Stop", serial: "State: RED", durationMs: 3000, pill: "red", red: true, yellow: false, green: false, blink: false },
  { name: "2. Red + Yellow", serial: "State: RED + YELLOW", durationMs: 1000, pill: "yellow", red: true, yellow: true, green: false, blink: false },
  { name: "3. Green Go", serial: "State: GREEN", durationMs: 3000, pill: "green", red: false, yellow: false, green: true, blink: false },
  { name: "4. Green Blink (3x)", serial: "State: GREEN BLINK", durationMs: 3000, pill: "green", red: false, yellow: false, green: true, blink: true },
  { name: "5. Yellow Warning", serial: "State: YELLOW", durationMs: 1500, pill: "yellow", red: false, yellow: true, green: false, blink: false }
];

const els = {
  lampRed: document.getElementById("lampRed"),
  lampYellow: document.getElementById("lampYellow"),
  lampGreen: document.getElementById("lampGreen"),
  phaseBadge: document.getElementById("phaseBadge"),
  phaseName: document.getElementById("phaseName"),
  phaseTimer: document.getElementById("phaseTimer"),
  progressPct: document.getElementById("progressPct"),
  progressBar: document.getElementById("progressBar"),
  pin8State: document.getElementById("pin8State"),
  pin10State: document.getElementById("pin10State"),
  pin12State: document.getElementById("pin12State"),
  phaseList: Array.from(document.querySelectorAll("#phaseList li")),
  serialLog: document.getElementById("serialLog"),
  serialMode: document.getElementById("serialMode"),
  toggleBtn: document.getElementById("toggleBtn"),
  stepBtn: document.getElementById("stepBtn"),
  resetBtn: document.getElementById("resetBtn"),
  serialBtn: document.getElementById("serialBtn")
};

let phaseIndex = 0;
let elapsedInPhase = 0;
let running = true;
let liveSerial = false;
let lastTick = performance.now();

function appendSerial(text) {
  const stamp = new Date().toLocaleTimeString("en-GB", { hour12: false });
  els.serialLog.textContent += `[${stamp}] ${text}\n`;
  const lines = els.serialLog.textContent.trimEnd().split("\n");
  if (lines.length > 40) {
    els.serialLog.textContent = lines.slice(-40).join("\n") + "\n";
  }
  els.serialLog.scrollTop = els.serialLog.scrollHeight;
}

function setPinLabel(el, isHigh) {
  el.textContent = isHigh ? "HIGH (5V)" : "LOW (0V)";
  el.className = isHigh ? "high" : "low";
}

function enterPhase(idx, emitLog = true) {
  phaseIndex = idx % PHASES.length;
  elapsedInPhase = 0;
  const p = PHASES[phaseIndex];
  els.phaseBadge.textContent = p.serial;
  els.phaseBadge.className = `phase-pill ${p.pill}`;
  els.phaseName.textContent = p.name;
  els.phaseList.forEach((li, i) => li.classList.toggle("active", i === phaseIndex));
  if (emitLog && !liveSerial) {
    appendSerial(p.serial);
  }
}

function renderState() {
  const p = PHASES[phaseIndex];
  let greenOn = p.green;
  if (p.blink) {
    // Mirrors sketch loop: 500ms LOW then 500ms HIGH repeated 3 times
    greenOn = Math.floor(elapsedInPhase / 500) % 2 === 1;
  }

  els.lampRed.classList.toggle("active", p.red);
  els.lampYellow.classList.toggle("active", p.yellow);
  els.lampGreen.classList.toggle("active", greenOn);

  setPinLabel(els.pin8State, p.red);
  setPinLabel(els.pin10State, p.yellow);
  setPinLabel(els.pin12State, greenOn);

  const rem = Math.max(0, (p.durationMs - elapsedInPhase) / 1000);
  const pct = Math.min(100, Math.round((elapsedInPhase / p.durationMs) * 100));
  els.phaseTimer.textContent = `${rem.toFixed(1)} s`;
  els.progressPct.textContent = `${pct}%`;
  els.progressBar.style.width = `${pct}%`;
}

function tick(now) {
  const dt = now - lastTick;
  lastTick = now;
  if (running && !liveSerial) {
    elapsedInPhase += dt;
    if (elapsedInPhase >= PHASES[phaseIndex].durationMs) {
      enterPhase(phaseIndex + 1, true);
    }
    renderState();
  } else if (running && liveSerial) {
    elapsedInPhase = Math.min(PHASES[phaseIndex].durationMs, elapsedInPhase + dt);
    renderState();
  }
  requestAnimationFrame(tick);
}

els.toggleBtn.addEventListener("click", () => {
  running = !running;
  els.toggleBtn.textContent = running ? "Pause Simulation" : "Resume Simulation";
});

els.stepBtn.addEventListener("click", () => {
  enterPhase(phaseIndex + 1, true);
  renderState();
});

els.resetBtn.addEventListener("click", () => {
  els.serialLog.textContent = "";
  appendSerial("Traffic Light Controller Ready");
  enterPhase(0, true);
  renderState();
});

els.serialBtn.addEventListener("click", async () => {
  if (!("serial" in navigator)) {
    appendSerial("Web Serial requires Chrome or Edge over HTTPS/localhost.");
    return;
  }
  try {
    const port = await navigator.serial.requestPort();
    await port.open({ baudRate: 9600 });
    liveSerial = true;
    els.serialMode.textContent = "Live Arduino USB";
    appendSerial("Connected to Arduino Serial (9600 baud)");
    const decoder = new TextDecoderStream();
    port.readable.pipeTo(decoder.writable);
    const reader = decoder.readable.getReader();
    let buffer = "";
    while (true) {
      const { value, done } = await reader.read();
      if (done) break;
      buffer += value;
      const lines = buffer.split(/\r?\n/);
      buffer = lines.pop() || "";
      for (const line of lines) {
        const clean = line.trim();
        if (!clean) continue;
        appendSerial(clean);
        const idx = PHASES.findIndex((p) => p.serial === clean);
        if (idx !== -1) {
          enterPhase(idx, false);
          renderState();
        }
      }
    }
  } catch (err) {
    liveSerial = false;
    els.serialMode.textContent = "Simulated Output";
    appendSerial(`Serial stopped: ${err.message}`);
  }
});

appendSerial("Traffic Light Controller Ready");
enterPhase(0, true);
renderState();
requestAnimationFrame(tick);
