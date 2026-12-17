const canvas = document.getElementById("gameCanvas");
const ctx = canvas.getContext("2d");

const ui = {
  modeVal: document.getElementById("modeVal"),
  levelVal: document.getElementById("levelVal"),
  score: document.getElementById("scoreVal"),
  best: document.getElementById("bestVal"),
  lives: document.getElementById("livesVal"),
  totalBricks: document.getElementById("totalBricksLabel"),
  totalContribs: document.getElementById("totalContribsLabel"),
  overlay: document.getElementById("overlay"),
  overlayTitle: document.getElementById("overlayTitle"),
  overlayDesc: document.getElementById("overlayDesc"),
  startBtn: document.getElementById("startBtn"),
  restartBtn: document.getElementById("restartBtn"),
  soundBtn: document.getElementById("soundBtn"),
  playerInput: document.getElementById("playerInput"),
  levelInput: document.getElementById("levelInput"),
  goLevelBtn: document.getElementById("goLevelBtn"),
  speedSelect: document.getElementById("speedSelect"),
  heightSelect: document.getElementById("heightSelect"),
  lastBrickInfo: document.getElementById("lastBrickInfo"),
  modeBtns: Array.from(document.querySelectorAll(".mode-btn"))
};

const BASE_FRAME_MS = 1000 / 60;
const SPEED_PRESETS = {
  slow: 2.9,
  medium: 3.8,
  fast: 4.9
};
const ALLOWED_HEIGHTS = [480, 580, 700, 840];

const MONTHS = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"];
const STREAK_COLORS = {
  FIRST_QUARTILE: "#38bdf8",   // Sky Cyan (Low commits)
  SECOND_QUARTILE: "#10b981",  // Emerald Mint (Medium commits)
  THIRD_QUARTILE: "#8b5cf6",   // Electric Violet (High commits)
  FOURTH_QUARTILE: "#f43f5e"   // Vibrant Coral Rose (Peak commits)
};

let soundOn = true;
let audioCtx = null;
let calendarData = null;
let mode = "streak"; // streak | easy | medium | hard | random
let currentLevel = 1;
let ballSpeedPreset = "medium";
let playfieldHeight = 580;
let lastFrameTs = 0;
let bricks = [];
let voidCells = [];
let obstacles = [];
let monthLabels = [];
let balls = [];
let particles = [];
let powerUps = [];
let paddle = { x: 495, y: 544, w: 150, h: 14, baseW: 150, speed: 10 };
let keys = { left: false, right: false };
let gameState = "ready";
let score = 0;
let bestScore = 0;
let combo = 1;
let lives = 3;
let wideTimer = 0;

function getPlayerKey() {
  const name = (ui.playerInput.value || "guest").trim().toLowerCase().replace(/[^a-z0-9_-]/g, "") || "guest";
  return `ranveer_bb_save_v2:${name}`;
}

function loadPlayerSave() {
  try {
    const raw = localStorage.getItem(getPlayerKey());
    return raw ? JSON.parse(raw) : { easy: 1, medium: 1, hard: 1, bestScore: 0, lastMode: "streak", ballSpeed: "medium", playfieldHeight: 580 };
  } catch {
    return { easy: 1, medium: 1, hard: 1, bestScore: 0, lastMode: "streak", ballSpeed: "medium", playfieldHeight: 580 };
  }
}

function writePlayerSave(patch = {}) {
  const cur = loadPlayerSave();
  const next = { ...cur, ...patch };
  bestScore = Math.max(bestScore, next.bestScore || 0);
  ui.best.textContent = bestScore;
  try {
    localStorage.setItem(getPlayerKey(), JSON.stringify(next));
  } catch {}
}

// Deterministic seeded PRNG for 1,000 Easy, 1,000 Medium, 1,000 Hard levels
function mulberry32(seed) {
  let a = seed >>> 0;
  return function () {
    a |= 0;
    a = (a + 0x6d2b79f5) | 0;
    let t = Math.imul(a ^ (a >>> 15), 1 | a);
    t = (t + Math.imul(t ^ (t >>> 7), 61 | t)) ^ t;
    return ((t ^ (t >>> 14)) >>> 0) / 4294967296;
  };
}

function playBeep(freq, dur = 0.055, type = "triangle") {
  if (!soundOn) return;
  try {
    if (!audioCtx) audioCtx = new (window.AudioContext || window.webkitAudioContext)();
    const osc = audioCtx.createOscillator();
    const gain = audioCtx.createGain();
    osc.type = type;
    osc.frequency.value = freq;
    gain.gain.setValueAtTime(0.07, audioCtx.currentTime);
    gain.gain.exponentialRampToValueAtTime(0.001, audioCtx.currentTime + dur);
    osc.connect(gain);
    gain.connect(audioCtx.destination);
    osc.start();
    osc.stop(audioCtx.currentTime + dur);
  } catch {}
}

function buildStreakLevel(cal) {
  bricks = [];
  voidCells = [];
  obstacles = [];
  monthLabels = [];
  const weeks = (cal?.weeks || []).slice(-53);
  const cols = weeks.length || 53;
  const cw = 17.5;
  const ch = 17;
  const gx = 3;
  const gy = 3.5;
  const startX = 72;
  const startY = 44;

  let lastM = -1;
  weeks.forEach((week, wi) => {
    const days = week.contributionDays || [];
    if (days[0]?.date) {
      const m = new Date(days[0].date + "T00:00:00").getMonth();
      if (m !== lastM) {
        lastM = m;
        const mx = startX + wi * (cw + gx);
        if (!monthLabels.length || mx - monthLabels[monthLabels.length - 1].x >= 44) {
          monthLabels.push({ x: mx, label: MONTHS[m] });
        }
      }
    }
    days.slice(0, 7).forEach((day, di) => {
      const x = startX + wi * (cw + gx);
      const y = startY + di * (ch + gy);
      if (day.contributionCount > 0) {
        const hp = day.contributionLevel === "FOURTH_QUARTILE" ? 3 : day.contributionLevel === "THIRD_QUARTILE" ? 2 : 1;
        bricks.push({
          x, y, w: cw, h: ch, hp, maxHp: hp,
          color: STREAK_COLORS[day.contributionLevel] || "#2dd4bf",
          date: day.date, count: day.contributionCount, level: day.contributionLevel
        });
      } else {
        voidCells.push({ x, y, w: cw, h: ch });
      }
    });
  });

  ui.totalBricks.textContent = bricks.length;
  ui.totalContribs.textContent = cal?.totalContributions ?? bricks.reduce((s, b) => s + b.count, 0);
  ui.modeVal.textContent = "My Streak";
  ui.levelVal.textContent = "Live";
  paddle.baseW = 152;
}

function buildGeneratedLevel(diff, lv) {
  bricks = [];
  voidCells = [];
  obstacles = [];
  monthLabels = [];

  const seed = diff === "random"
    ? Math.floor(Math.random() * 9999999)
    : (diff === "easy" ? 10000 : diff === "medium" ? 200000 : 500000) + lv * 97;
  const rng = mulberry32(seed);

  const cols = 22;
  const rows = diff === "easy" ? 6 : diff === "medium" ? 7 : 8;
  const cw = 42;
  const ch = 18;
  const gap = 5;
  const startX = (canvas.width - (cols * (cw + gap) - gap)) / 2;
  const startY = 38;
  const palette = ["#5eead4", "#38bdf8", "#a78bfa", "#fb7185", "#fbbf24"];

  for (let r = 0; r < rows; r++) {
    for (let c = 0; c < cols; c++) {
      const pattern = (lv % 4 === 0 && (r + c) % 2 === 0) || rng() > (diff === "easy" ? 0.25 : 0.16);
      if (!pattern) continue;
      const maxHp = diff === "easy" ? 1 : diff === "medium" ? (rng() > 0.65 ? 2 : 1) : (rng() > 0.55 ? 3 : 2);
      bricks.push({
        x: startX + c * (cw + gap),
        y: startY + r * (ch + gap),
        w: cw, h: ch,
        hp: maxHp, maxHp,
        color: palette[(r + c + lv) % palette.length],
        date: `${diff.toUpperCase()} #${lv}`,
        count: maxHp * 10,
        level: maxHp >= 3 ? "FOURTH_QUARTILE" : "SECOND_QUARTILE"
      });
    }
  }

  // Obstacles in Hard levels (1..1000) and occasional Random levels!
  if (diff === "hard" || (diff === "random" && rng() > 0.4)) {
    const obsCount = diff === "hard" ? Math.min(6, 2 + Math.floor((lv % 12) / 3)) : 2;
    for (let i = 0; i < obsCount; i++) {
      const w = 78;
      const x = 110 + i * ((canvas.width - 260) / Math.max(1, obsCount - 1));
      const y = 248 + (i % 2) * 34;
      obstacles.push({
        x: Math.min(canvas.width - 100, x),
        y,
        w,
        h: 14,
        vx: (i % 2 === 0 ? 1 : -1) * (1.2 + (lv % 5) * 0.25)
      });
    }
  }

  paddle.baseW = diff === "easy" ? 170 : diff === "medium" ? 145 : 120;
  ui.modeVal.textContent = diff.toUpperCase();
  ui.levelVal.textContent = diff === "random" ? "RNG" : `${lv}/1000`;
}

function getBaseBallSpeed() {
  const base = SPEED_PRESETS[ballSpeedPreset] ?? SPEED_PRESETS.medium;
  const diffOffset = mode === "hard" ? 0.35 : mode === "medium" ? 0.15 : 0;
  return base + diffOffset;
}

function applyBallSpeedPreset(preset, persist = true) {
  ballSpeedPreset = SPEED_PRESETS[preset] ? preset : "medium";
  if (ui.speedSelect && ui.speedSelect.value !== ballSpeedPreset) {
    ui.speedSelect.value = ballSpeedPreset;
  }
  const targetSpeed = getBaseBallSpeed();
  for (const ball of balls) {
    const curMag = Math.hypot(ball.vx, ball.vy);
    if (curMag > 0.01) {
      ball.vx = (ball.vx / curMag) * targetSpeed;
      ball.vy = (ball.vy / curMag) * targetSpeed;
    }
  }
  if (persist) writePlayerSave({ ballSpeed: ballSpeedPreset });
}

function applyPlayfieldHeight(heightPx, persist = true) {
  const h = ALLOWED_HEIGHTS.includes(Number(heightPx)) ? Number(heightPx) : 580;
  playfieldHeight = h;
  canvas.height = h;
  paddle.y = h - 36;
  if (ui.heightSelect && String(ui.heightSelect.value) !== String(h)) {
    ui.heightSelect.value = String(h);
  }
  if (gameState !== "playing") {
    resetBall();
  } else {
    for (const ball of balls) {
      if (ball.y > paddle.y - ball.r - 2) ball.y = paddle.y - ball.r - 2;
    }
  }
  if (persist) writePlayerSave({ playfieldHeight: h });
}

function selectMode(newMode, explicitLv = null) {
  mode = newMode;
  ui.modeBtns.forEach((b) => b.classList.toggle("active", b.dataset.mode === mode));
  const saved = loadPlayerSave();
  bestScore = saved.bestScore || 0;
  ui.best.textContent = bestScore;

  if (saved.ballSpeed && SPEED_PRESETS[saved.ballSpeed]) {
    applyBallSpeedPreset(saved.ballSpeed, false);
  } else {
    applyBallSpeedPreset(ballSpeedPreset, false);
  }
  applyPlayfieldHeight(saved.playfieldHeight || playfieldHeight || 580, false);

  if (mode === "streak") {
    buildStreakLevel(calendarData);
    ui.lastBrickInfo.textContent = "Playing My Streak · Auto-synced with GitHub daily streak graph!";
  } else if (mode === "random") {
    buildGeneratedLevel("random", 1);
    ui.lastBrickInfo.textContent = "Playing Random Level · Fresh procedural bricks & bumpers!";
  } else {
    currentLevel = Math.max(1, Math.min(1000, explicitLv ?? saved[mode] ?? 1));
    ui.levelInput.value = currentLevel;
    buildGeneratedLevel(mode, currentLevel);
    ui.lastBrickInfo.textContent = `Resumed ${mode.toUpperCase()} Level ${currentLevel} / 1000 (Saved per player).`;
  }

  writePlayerSave({ lastMode: mode });
  paddle.w = paddle.baseW;
  paddle.x = (canvas.width - paddle.w) / 2;
  resetBall();
  if (gameState !== "playing") {
    ui.overlayTitle.textContent = mode === "streak"
      ? "Ready to Break Your Daily Streak Bricks?"
      : `${mode.toUpperCase()} Mode — Level ${mode === "random" ? "Random" : currentLevel}`;
    ui.overlay.classList.remove("hidden");
  }
}

function resetBall() {
  const spd = getBaseBallSpeed();
  const launchAngle = 0.52 * (Math.random() > 0.5 ? 1 : -1);
  balls = [{
    x: paddle.x + paddle.w / 2,
    y: paddle.y - 9,
    vx: spd * Math.sin(launchAngle),
    vy: -spd * Math.cos(launchAngle),
    r: 8,
    trail: []
  }];
}

function startGame() {
  score = 0;
  combo = 1;
  lives = 3;
  wideTimer = 0;
  particles = [];
  powerUps = [];
  if (mode === "streak") buildStreakLevel(calendarData);
  else if (mode === "random") buildGeneratedLevel("random", 1);
  else buildGeneratedLevel(mode, currentLevel);
  paddle.w = paddle.baseW;
  paddle.x = (canvas.width - paddle.w) / 2;
  resetBall();
  gameState = "playing";
  ui.overlay.classList.add("hidden");
  updateHud();
}

function updateHud() {
  ui.score.textContent = score;
  ui.lives.textContent = lives;
  ui.best.textContent = bestScore;
}

function spawnParticles(x, y, color, count = 12) {
  for (let i = 0; i < count; i++) {
    const a = Math.random() * Math.PI * 2;
    const s = 1.4 + Math.random() * 3.8;
    particles.push({ x, y, vx: Math.cos(a) * s, vy: Math.sin(a) * s, life: 1, color });
  }
}

function update(dt = 1) {
  if (keys.left) paddle.x -= paddle.speed * dt;
  if (keys.right) paddle.x += paddle.speed * dt;
  paddle.x = Math.max(12, Math.min(canvas.width - paddle.w - 12, paddle.x));

  if (wideTimer > 0) {
    wideTimer -= dt;
    if (wideTimer <= 0) {
      wideTimer = 0;
      paddle.w = paddle.baseW;
    }
  }

  for (let i = particles.length - 1; i >= 0; i--) {
    const p = particles[i];
    p.x += p.vx * dt;
    p.y += p.vy * dt;
    p.life -= 0.035 * dt;
    if (p.life <= 0) particles.splice(i, 1);
  }

  if (gameState !== "playing") return;

  for (const ob of obstacles) {
    ob.x += ob.vx * dt;
    if (ob.x <= 40 || ob.x + ob.w >= canvas.width - 40) ob.vx = -ob.vx;
  }

  for (let i = powerUps.length - 1; i >= 0; i--) {
    const pu = powerUps[i];
    pu.y += pu.vy * dt;
    if (pu.y >= paddle.y - 8 && pu.y <= paddle.y + paddle.h && pu.x >= paddle.x && pu.x <= paddle.x + paddle.w) {
      playBeep(760, 0.1, "sine");
      if (pu.kind === "WIDE") {
        paddle.w = paddle.baseW + 65;
        wideTimer = 540;
      } else if (balls.length < 4 && balls[0]) {
        balls.push({ x: balls[0].x, y: balls[0].y, vx: -balls[0].vx, vy: balls[0].vy, r: 8, trail: [] });
      }
      powerUps.splice(i, 1);
    } else if (pu.y > canvas.height + 20) {
      powerUps.splice(i, 1);
    }
  }

  for (let bi = balls.length - 1; bi >= 0; bi--) {
    const ball = balls[bi];
    ball.trail.push({ x: ball.x, y: ball.y });
    if (ball.trail.length > 9) ball.trail.shift();

    ball.x += ball.vx * dt;
    ball.y += ball.vy * dt;

    if (ball.x - ball.r <= 8) { ball.x = 8 + ball.r; ball.vx = Math.abs(ball.vx); playBeep(280); }
    if (ball.x + ball.r >= canvas.width - 8) { ball.x = canvas.width - 8 - ball.r; ball.vx = -Math.abs(ball.vx); playBeep(280); }
    if (ball.y - ball.r <= 8) { ball.y = 8 + ball.r; ball.vy = Math.abs(ball.vy); playBeep(320); }

    // Solid Obstacles (Hard levels)
    for (const ob of obstacles) {
      if (ball.x + ball.r >= ob.x && ball.x - ball.r <= ob.x + ob.w && ball.y + ball.r >= ob.y && ball.y - ball.r <= ob.y + ob.h) {
        ball.vy = ball.y < ob.y + ob.h / 2 ? -Math.abs(ball.vy) : Math.abs(ball.vy);
        playBeep(190, 0.04, "square");
        break;
      }
    }

    // Paddle bounce
    if (ball.vy > 0 && ball.y + ball.r >= paddle.y && ball.y - ball.r <= paddle.y + paddle.h && ball.x >= paddle.x - 4 && ball.x <= paddle.x + paddle.w + 4) {
      const hit = (ball.x - (paddle.x + paddle.w / 2)) / (paddle.w / 2);
      const baseSpeed = getBaseBallSpeed();
      const speed = Math.min(baseSpeed * 1.22, Math.max(baseSpeed, Math.hypot(ball.vx, ball.vy) * 1.006));
      const angle = hit * (Math.PI / 3);
      ball.vx = speed * Math.sin(angle);
      ball.vy = -speed * Math.cos(angle);
      ball.y = paddle.y - ball.r - 1;
      combo = 1;
      playBeep(440);
    }

    // Brick collision
    for (let k = bricks.length - 1; k >= 0; k--) {
      const b = bricks[k];
      if (ball.x + ball.r >= b.x && ball.x - ball.r <= b.x + b.w && ball.y + ball.r >= b.y && ball.y - ball.r <= b.y + b.h) {
        const ox = Math.min(ball.x + ball.r - b.x, b.x + b.w - (ball.x - ball.r));
        const oy = Math.min(ball.y + ball.r - b.y, b.y + b.h - (ball.y - ball.r));
        if (ox < oy) ball.vx = -ball.vx; else ball.vy = -ball.vy;

        b.hp--;
        spawnParticles(b.x + b.w / 2, b.y + b.h / 2, b.color, b.hp <= 0 ? 12 : 6);
        if (b.hp <= 0) {
          score += b.count * 10 * combo;
          combo = Math.min(12, combo + 1);
          bestScore = Math.max(bestScore, score);
          writePlayerSave({ bestScore });
          ui.lastBrickInfo.textContent = `Cleared: ${b.date} (${b.count} commits) · Score: ${score}`;
          playBeep(500 + combo * 30);
          if (b.level === "FOURTH_QUARTILE" || Math.random() < 0.14) {
            powerUps.push({ x: b.x + b.w / 2, y: b.y + b.h / 2, vy: 2.5, kind: Math.random() < 0.5 ? "WIDE" : "MULTI" });
          }
          bricks.splice(k, 1);
        } else {
          score += 20;
          playBeep(370);
        }
        updateHud();
        break;
      }
    }

    if (ball.y - ball.r > canvas.height) balls.splice(bi, 1);
  }

  if (bricks.length === 0) {
    gameState = "won";
    playBeep(880, 0.25, "sine");
    if (mode === "easy" || mode === "medium" || mode === "hard") {
      currentLevel = Math.min(1000, currentLevel + 1);
      ui.levelInput.value = currentLevel;
      writePlayerSave({ [mode]: currentLevel, bestScore });
    }
    ui.overlayTitle.textContent = mode === "streak" ? "🏆 GitHub Streak Cleared!" : `🏆 Level Cleared! Next: #${currentLevel}`;
    ui.overlayDesc.textContent = `Score: ${score.toLocaleString()} · Your progress has been saved automatically!`;
    ui.startBtn.textContent = mode === "streak" ? "Play Again" : `▶ Play Level ${currentLevel}`;
    ui.overlay.classList.remove("hidden");
  } else if (balls.length === 0) {
    lives--;
    combo = 1;
    updateHud();
    if (lives <= 0) {
      gameState = "lost";
      playBeep(160, 0.28, "sawtooth");
      ui.overlayTitle.textContent = "💥 Out of Lives!";
      ui.overlayDesc.textContent = `Final Score: ${score.toLocaleString()} · Your unlocked level is saved.`;
      ui.startBtn.textContent = "Retry Level";
      ui.overlay.classList.remove("hidden");
    } else {
      resetBall();
    }
  }
}

function draw() {
  // Creamy Cyan Graph Background (#e6fbf9)
  ctx.fillStyle = "#e6fbf9";
  ctx.fillRect(0, 0, canvas.width, canvas.height);

  // Subtle visible creamy-cyan grid lines
  ctx.strokeStyle = "rgba(13, 148, 136, 0.08)";
  ctx.lineWidth = 1;
  for (let x = 0; x < canvas.width; x += 32) {
    ctx.beginPath(); ctx.moveTo(x, 0); ctx.lineTo(x, canvas.height); ctx.stroke();
  }
  for (let y = 0; y < canvas.height; y += 32) {
    ctx.beginPath(); ctx.moveTo(0, y); ctx.lineTo(canvas.width, y); ctx.stroke();
  }

  // Exact Month & Weekday Labels for My Streak mode
  if (mode === "streak") {
    ctx.fillStyle = "#0f766e";
    ctx.font = "bold 11px Segoe UI";
    ctx.textAlign = "left";
    for (const m of monthLabels) ctx.fillText(m.label, m.x, 28);
    ctx.textAlign = "right";
    ctx.fillText("Mon", 60, 44 + 1 * 20.5 + 12);
    ctx.fillText("Wed", 60, 44 + 3 * 20.5 + 12);
    ctx.fillText("Fri", 60, 44 + 5 * 20.5 + 12);
  }

  // Empty 0-commit cells with visible border
  ctx.fillStyle = "#d9f4f1";
  ctx.strokeStyle = "#9ee5de";
  ctx.lineWidth = 1;
  for (const c of voidCells) {
    ctx.beginPath();
    ctx.roundRect(c.x, c.y, c.w, c.h, 3.5);
    ctx.fill();
    ctx.stroke();
  }

  // Active Bricks
  for (const b of bricks) {
    ctx.save();
    ctx.fillStyle = b.color;
    ctx.beginPath();
    ctx.roundRect(b.x, b.y, b.w, b.h, 4);
    ctx.fill();
    ctx.strokeStyle = b.hp > 1 ? "#ffffff" : "#99f6e4";
    ctx.lineWidth = b.hp > 1 ? 1.8 : 1;
    ctx.stroke();
    ctx.restore();
  }

  // Solid Obstacles (Hard levels)
  for (const ob of obstacles) {
    ctx.save();
    ctx.fillStyle = "#475569";
    ctx.beginPath();
    ctx.roundRect(ob.x, ob.y, ob.w, ob.h, 6);
    ctx.fill();
    ctx.strokeStyle = "#ffffff";
    ctx.lineWidth = 2;
    ctx.stroke();
    ctx.restore();
  }

  // PowerUps
  for (const pu of powerUps) {
    ctx.save();
    ctx.fillStyle = pu.kind === "WIDE" ? "#fbbf24" : "#38bdf8";
    ctx.beginPath();
    ctx.roundRect(pu.x - 19, pu.y - 9, 38, 18, 9);
    ctx.fill();
    ctx.fillStyle = "#0f172a";
    ctx.font = "bold 10px Segoe UI";
    ctx.textAlign = "center";
    ctx.fillText(pu.kind, pu.x, pu.y + 3.5);
    ctx.restore();
  }

  // Clay Slider / Paddle
  const grad = ctx.createLinearGradient(paddle.x, 0, paddle.x + paddle.w, 0);
  grad.addColorStop(0, "#06b6d4");
  grad.addColorStop(0.5, "#6366f1");
  grad.addColorStop(1, "#ec4899");
  ctx.save();
  ctx.fillStyle = grad;
  ctx.beginPath();
  ctx.roundRect(paddle.x, paddle.y, paddle.w, paddle.h, 7);
  ctx.fill();
  ctx.strokeStyle = "#ffffff";
  ctx.lineWidth = 2;
  ctx.stroke();
  ctx.restore();

  // Balls
  for (const ball of balls) {
    ball.trail.forEach((pt, idx) => {
      ctx.beginPath();
      ctx.arc(pt.x, pt.y, ball.r * ((idx + 1) / ball.trail.length) * 0.85, 0, Math.PI * 2);
      ctx.fillStyle = `rgba(13, 148, 136, ${(idx + 1) * 0.04})`;
      ctx.fill();
    });
    ctx.save();
    ctx.fillStyle = "#0f766e";
    ctx.beginPath();
    ctx.arc(ball.x, ball.y, ball.r, 0, Math.PI * 2);
    ctx.fill();
    ctx.strokeStyle = "#ffffff";
    ctx.lineWidth = 2.5;
    ctx.stroke();
    ctx.restore();
  }

  for (const p of particles) {
    ctx.save();
    ctx.globalAlpha = Math.max(0, p.life);
    ctx.fillStyle = p.color;
    ctx.fillRect(p.x - 2.5, p.y - 2.5, 5, 5);
    ctx.restore();
  }
}

function loop(now) {
  if (!lastFrameTs) lastFrameTs = now;
  const dt = Math.min(2.0, Math.max(0.25, (now - lastFrameTs) / BASE_FRAME_MS));
  lastFrameTs = now;
  update(dt);
  draw();
  requestAnimationFrame(loop);
}

canvas.addEventListener("pointermove", (e) => {
  const rect = canvas.getBoundingClientRect();
  paddle.x = ((e.clientX - rect.left) * canvas.width) / rect.width - paddle.w / 2;
});

canvas.addEventListener("touchstart", (e) => {
  if (e.touches && e.touches[0]) {
    const rect = canvas.getBoundingClientRect();
    paddle.x = ((e.touches[0].clientX - rect.left) * canvas.width) / rect.width - paddle.w / 2;
  }
}, { passive: true });

canvas.addEventListener("touchmove", (e) => {
  e.preventDefault();
  const rect = canvas.getBoundingClientRect();
  paddle.x = ((e.touches[0].clientX - rect.left) * canvas.width) / rect.width - paddle.w / 2;
}, { passive: false });

window.addEventListener("keydown", (e) => {
  if (document.activeElement && ["INPUT", "TEXTAREA", "SELECT"].includes(document.activeElement.tagName)) return;
  if (e.key === "ArrowLeft" || e.key === "a" || e.key === "A") keys.left = true;
  if (e.key === "ArrowRight" || e.key === "d" || e.key === "D") keys.right = true;
  if (e.key === " " && gameState !== "playing") { e.preventDefault(); startGame(); }
});
window.addEventListener("keyup", (e) => {
  if (e.key === "ArrowLeft" || e.key === "a" || e.key === "A") keys.left = false;
  if (e.key === "ArrowRight" || e.key === "d" || e.key === "D") keys.right = false;
});

ui.modeBtns.forEach((b) => b.addEventListener("click", () => selectMode(b.dataset.mode)));
ui.goLevelBtn.addEventListener("click", () => {
  const lv = parseInt(ui.levelInput.value, 10) || 1;
  selectMode(mode === "streak" || mode === "random" ? "easy" : mode, lv);
});
ui.playerInput.addEventListener("change", () => selectMode(mode));
if (ui.speedSelect) {
  ui.speedSelect.addEventListener("change", () => applyBallSpeedPreset(ui.speedSelect.value));
}
if (ui.heightSelect) {
  ui.heightSelect.addEventListener("change", () => applyPlayfieldHeight(ui.heightSelect.value));
}
ui.startBtn.addEventListener("click", startGame);
ui.restartBtn.addEventListener("click", startGame);
ui.soundBtn.addEventListener("click", () => {
  soundOn = !soundOn;
  ui.soundBtn.textContent = soundOn ? "🔊 Sound" : "🔇 Muted";
});

(async function init() {
  try {
    const res = await fetch("calendar-data.json");
    calendarData = await res.json();
  } catch {}
  selectMode("streak");
  requestAnimationFrame(loop);

  // Live refresh contribution graph in background
  try {
    const r = await fetch("https://github-contributions-api.jogruber.de/v4/ranveeramilkanthwar-cyber?y=last");
    const data = await r.json();
    if (data?.contributions?.length) {
      const levelMap = ["NONE", "FIRST_QUARTILE", "SECOND_QUARTILE", "THIRD_QUARTILE", "FOURTH_QUARTILE"];
      const weeks = [];
      for (let i = 0; i < data.contributions.length; i += 7) {
        weeks.push({
          contributionDays: data.contributions.slice(i, i + 7).map((d) => ({
            date: d.date, contributionCount: d.count, contributionLevel: levelMap[d.level] || "NONE"
          }))
        });
      }
      calendarData = {
        totalContributions: data.total?.lastYear ?? data.contributions.reduce((s, d) => s + d.count, 0),
        weeks
      };
      if (mode === "streak" && gameState !== "playing") {
        buildStreakLevel(calendarData);
        resetBall();
      }
    }
  } catch {}
})();
