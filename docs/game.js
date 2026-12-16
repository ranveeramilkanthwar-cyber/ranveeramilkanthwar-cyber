const canvas = document.getElementById("gameCanvas");
const ctx = canvas.getContext("2d");

const ui = {
  score: document.getElementById("scoreVal"),
  combo: document.getElementById("comboVal"),
  bricksLeft: document.getElementById("bricksLeftVal"),
  lives: document.getElementById("livesVal"),
  totalBricks: document.getElementById("totalBricksLabel"),
  totalContribs: document.getElementById("totalContribsLabel"),
  overlay: document.getElementById("overlay"),
  overlayTitle: document.getElementById("overlayTitle"),
  overlayDesc: document.getElementById("overlayDesc"),
  startBtn: document.getElementById("startBtn"),
  restartBtn: document.getElementById("restartBtn"),
  soundBtn: document.getElementById("soundBtn"),
  loadUserBtn: document.getElementById("loadUserBtn"),
  userInput: document.getElementById("userInput"),
  lastBrickInfo: document.getElementById("lastBrickInfo")
};

const LEVEL_COLORS = {
  FIRST_QUARTILE: "#38bdf8",
  SECOND_QUARTILE: "#34d399",
  THIRD_QUARTILE: "#a78bfa",
  FOURTH_QUARTILE: "#fb7185"
};

let soundOn = true;
let audioCtx = null;
let calendarData = null;
let bricks = [];
let voidCells = [];
let balls = [];
let particles = [];
let powerUps = [];
let paddle = { x: 495, y: 500, w: 150, h: 14, baseW: 150, speed: 9 };
let keys = { left: false, right: false };
let gameState = "ready"; // ready | playing | won | lost
let score = 0;
let combo = 1;
let lives = 3;
let wideTimer = 0;

function playBeep(freq, dur = 0.06, type = "triangle") {
  if (!soundOn) return;
  try {
    if (!audioCtx) audioCtx = new (window.AudioContext || window.webkitAudioContext)();
    const osc = audioCtx.createOscillator();
    const gain = audioCtx.createGain();
    osc.type = type;
    osc.frequency.value = freq;
    gain.gain.setValueAtTime(0.08, audioCtx.currentTime);
    gain.gain.exponentialRampToValueAtTime(0.001, audioCtx.currentTime + dur);
    osc.connect(gain);
    gain.connect(audioCtx.destination);
    osc.start();
    osc.stop(audioCtx.currentTime + dur);
  } catch {}
}

function resetBallOnPaddle() {
  balls = [{
    x: paddle.x + paddle.w / 2,
    y: paddle.y - 9,
    vx: 4.4 * (Math.random() > 0.5 ? 1 : -1),
    vy: -5.2,
    r: 8,
    trail: []
  }];
}

function buildGridFromCalendar(cal) {
  bricks = [];
  voidCells = [];
  const weeks = (cal.weeks || []).slice(-53);
  const cols = weeks.length || 53;
  const cw = 18;
  const ch = 18;
  const gx = 3;
  const gy = 4;
  const totalW = cols * (cw + gx) - gx;
  const startX = (canvas.width - totalW) / 2;
  const startY = 34;

  weeks.forEach((week, wi) => {
    (week.contributionDays || []).slice(0, 7).forEach((day, di) => {
      const x = startX + wi * (cw + gx);
      const y = startY + di * (ch + gy);
      if (day.contributionCount > 0) {
        const strong = day.contributionLevel === "THIRD_QUARTILE" || day.contributionLevel === "FOURTH_QUARTILE";
        bricks.push({
          x, y, w: cw, h: ch,
          hp: strong ? 2 : 1,
          maxHp: strong ? 2 : 1,
          color: LEVEL_COLORS[day.contributionLevel] || "#00f5d4",
          date: day.date,
          count: day.contributionCount,
          level: day.contributionLevel
        });
      } else {
        voidCells.push({ x, y, w: cw, h: ch });
      }
    });
  });

  ui.totalBricks.textContent = bricks.length;
  ui.totalContribs.textContent = cal.totalContributions ?? bricks.reduce((s, b) => s + b.count, 0);
  updateHud();
}

function startNewGame() {
  score = 0;
  combo = 1;
  lives = 3;
  wideTimer = 0;
  paddle.w = paddle.baseW;
  paddle.x = (canvas.width - paddle.w) / 2;
  particles = [];
  powerUps = [];
  if (calendarData) buildGridFromCalendar(calendarData);
  resetBallOnPaddle();
  gameState = "playing";
  ui.overlay.classList.add("hidden");
  updateHud();
}

function updateHud() {
  ui.score.textContent = score;
  ui.combo.textContent = `${combo}x`;
  ui.bricksLeft.textContent = bricks.length;
  ui.lives.textContent = lives;
}

function spawnParticles(x, y, color, count = 12) {
  for (let i = 0; i < count; i++) {
    const ang = Math.random() * Math.PI * 2;
    const spd = 1.5 + Math.random() * 4;
    particles.push({
      x, y,
      vx: Math.cos(ang) * spd,
      vy: Math.sin(ang) * spd,
      life: 1,
      color
    });
  }
}

function maybeSpawnPowerUp(b) {
  if (b.level === "FOURTH_QUARTILE" || Math.random() < 0.14) {
    const kind = Math.random() < 0.5 ? "WIDE" : "MULTI";
    powerUps.push({
      x: b.x + b.w / 2,
      y: b.y + b.h / 2,
      vy: 2.6,
      kind
    });
  }
}

function update() {
  if (keys.left) paddle.x -= paddle.speed;
  if (keys.right) paddle.x += paddle.speed;
  paddle.x = Math.max(12, Math.min(canvas.width - paddle.w - 12, paddle.x));

  if (wideTimer > 0) {
    wideTimer--;
    if (wideTimer === 0) paddle.w = paddle.baseW;
  }

  for (let i = particles.length - 1; i >= 0; i--) {
    const p = particles[i];
    p.x += p.vx;
    p.y += p.vy;
    p.life -= 0.032;
    if (p.life <= 0) particles.splice(i, 1);
  }

  if (gameState !== "playing") return;

  for (let i = powerUps.length - 1; i >= 0; i--) {
    const pu = powerUps[i];
    pu.y += pu.vy;
    if (pu.y >= paddle.y - 10 && pu.y <= paddle.y + paddle.h && pu.x >= paddle.x && pu.x <= paddle.x + paddle.w) {
      playBeep(740, 0.12, "sine");
      if (pu.kind === "WIDE") {
        paddle.w = 225;
        wideTimer = 600;
      } else if (balls.length < 4 && balls[0]) {
        balls.push({
          x: balls[0].x,
          y: balls[0].y,
          vx: -balls[0].vx,
          vy: balls[0].vy,
          r: 8,
          trail: []
        });
      }
      powerUps.splice(i, 1);
    } else if (pu.y > canvas.height + 20) {
      powerUps.splice(i, 1);
    }
  }

  for (let bi = balls.length - 1; bi >= 0; bi--) {
    const ball = balls[bi];
    ball.trail.push({ x: ball.x, y: ball.y });
    if (ball.trail.length > 8) ball.trail.shift();

    ball.x += ball.vx;
    ball.y += ball.vy;

    if (ball.x - ball.r <= 8) { ball.x = 8 + ball.r; ball.vx = Math.abs(ball.vx); playBeep(280); }
    if (ball.x + ball.r >= canvas.width - 8) { ball.x = canvas.width - 8 - ball.r; ball.vx = -Math.abs(ball.vx); playBeep(280); }
    if (ball.y - ball.r <= 8) { ball.y = 8 + ball.r; ball.vy = Math.abs(ball.vy); playBeep(320); }

    // Paddle bounce
    if (
      ball.vy > 0 &&
      ball.y + ball.r >= paddle.y &&
      ball.y - ball.r <= paddle.y + paddle.h &&
      ball.x >= paddle.x - 4 &&
      ball.x <= paddle.x + paddle.w + 4
    ) {
      const hitOffset = (ball.x - (paddle.x + paddle.w / 2)) / (paddle.w / 2);
      const speed = Math.min(9.2, Math.hypot(ball.vx, ball.vy) * 1.015);
      const angle = hitOffset * (Math.PI / 3);
      ball.vx = speed * Math.sin(angle);
      ball.vy = -speed * Math.cos(angle);
      ball.y = paddle.y - ball.r - 1;
      combo = 1;
      playBeep(440);
      updateHud();
    }

    // Brick collision
    for (let k = bricks.length - 1; k >= 0; k--) {
      const b = bricks[k];
      if (
        ball.x + ball.r >= b.x &&
        ball.x - ball.r <= b.x + b.w &&
        ball.y + ball.r >= b.y &&
        ball.y - ball.r <= b.y + b.h
      ) {
        const overlapX = Math.min(ball.x + ball.r - b.x, b.x + b.w - (ball.x - ball.r));
        const overlapY = Math.min(ball.y + ball.r - b.y, b.y + b.h - (ball.y - ball.r));
        if (overlapX < overlapY) ball.vx = -ball.vx;
        else ball.vy = -ball.vy;

        b.hp--;
        spawnParticles(b.x + b.w / 2, b.y + b.h / 2, b.color, b.hp <= 0 ? 14 : 6);
        if (b.hp <= 0) {
          score += b.count * 10 * combo;
          combo = Math.min(12, combo + 1);
          ui.lastBrickInfo.textContent = `Smashed: ${b.date} (${b.count} GitHub commits) · +${b.count * 10 * (combo - 1 || 1)} pts!`;
          playBeep(520 + combo * 35);
          maybeSpawnPowerUp(b);
          bricks.splice(k, 1);
        } else {
          score += 25;
          playBeep(390);
        }
        updateHud();
        break;
      }
    }

    if (ball.y - ball.r > canvas.height) {
      balls.splice(bi, 1);
    }
  }

  if (bricks.length === 0) {
    gameState = "won";
    playBeep(880, 0.25, "sine");
    ui.overlayTitle.textContent = "🏆 All Contribution Bricks Cleared!";
    ui.overlayDesc.textContent = `Final Score: ${score.toLocaleString()} points! Every active day on the graph smashed.`;
    ui.startBtn.textContent = "Play Again";
    ui.overlay.classList.remove("hidden");
  } else if (balls.length === 0) {
    lives--;
    combo = 1;
    updateHud();
    if (lives <= 0) {
      gameState = "lost";
      playBeep(160, 0.3, "sawtooth");
      ui.overlayTitle.textContent = "💥 Game Over!";
      ui.overlayDesc.textContent = `Score: ${score.toLocaleString()} · ${bricks.length} contribution bricks left.`;
      ui.startBtn.textContent = "Try Again";
      ui.overlay.classList.remove("hidden");
    } else {
      resetBallOnPaddle();
    }
  }
}

function draw() {
  ctx.clearRect(0, 0, canvas.width, canvas.height);

  // Subtle light blueprint grid
  ctx.strokeStyle = "rgba(99, 102, 241, 0.06)";
  ctx.lineWidth = 1;
  for (let x = 0; x < canvas.width; x += 36) {
    ctx.beginPath(); ctx.moveTo(x, 0); ctx.lineTo(x, canvas.height); ctx.stroke();
  }

  // Empty calendar days (soft pastel clay slots)
  ctx.fillStyle = "#e8eefc";
  for (const c of voidCells) {
    ctx.beginPath();
    ctx.roundRect(c.x, c.y, c.w, c.h, 4);
    ctx.fill();
  }

  // Active contribution bricks (puffy glossy clay bricks)
  for (const b of bricks) {
    ctx.save();
    ctx.fillStyle = b.color;
    ctx.globalAlpha = b.hp === 2 ? 1 : 0.92;
    ctx.shadowColor = "rgba(99, 102, 241, 0.22)";
    ctx.shadowBlur = 6;
    ctx.shadowOffsetY = 3;
    ctx.beginPath();
    ctx.roundRect(b.x, b.y, b.w, b.h, 5);
    ctx.fill();
    ctx.strokeStyle = b.hp === 2 ? "#ffffff" : "rgba(255,255,255,0.7)";
    ctx.lineWidth = b.hp === 2 ? 1.8 : 1;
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
    ctx.strokeStyle = "#ffffff";
    ctx.lineWidth = 1.5;
    ctx.stroke();
    ctx.fillStyle = "#0f172a";
    ctx.font = "bold 10px Segoe UI";
    ctx.textAlign = "center";
    ctx.fillText(pu.kind, pu.x, pu.y + 3.5);
    ctx.restore();
  }

  // Clay Slider / Paddle
  const grad = ctx.createLinearGradient(paddle.x, 0, paddle.x + paddle.w, 0);
  grad.addColorStop(0, "#38bdf8");
  grad.addColorStop(0.5, "#8b5cf6");
  grad.addColorStop(1, "#fb7185");
  ctx.save();
  ctx.fillStyle = grad;
  ctx.shadowColor = "rgba(99, 102, 241, 0.35)";
  ctx.shadowBlur = 12;
  ctx.shadowOffsetY = 4;
  ctx.beginPath();
  ctx.roundRect(paddle.x, paddle.y, paddle.w, paddle.h, 8);
  ctx.fill();
  ctx.strokeStyle = "#ffffff";
  ctx.lineWidth = 2;
  ctx.stroke();
  ctx.restore();

  // Glossy Ball & pastel trail
  for (const ball of balls) {
    ball.trail.forEach((pt, idx) => {
      ctx.beginPath();
      ctx.arc(pt.x, pt.y, ball.r * ((idx + 1) / ball.trail.length) * 0.85, 0, Math.PI * 2);
      ctx.fillStyle = `rgba(99, 102, 241, ${(idx + 1) * 0.04})`;
      ctx.fill();
    });
    ctx.save();
    ctx.fillStyle = "#4f46e5";
    ctx.shadowColor = "rgba(79, 70, 229, 0.35)";
    ctx.shadowBlur = 10;
    ctx.beginPath();
    ctx.arc(ball.x, ball.y, ball.r, 0, Math.PI * 2);
    ctx.fill();
    ctx.strokeStyle = "#ffffff";
    ctx.lineWidth = 2.5;
    ctx.stroke();
    ctx.restore();
  }

  // Shatter particles
  for (const p of particles) {
    ctx.save();
    ctx.globalAlpha = Math.max(0, p.life);
    ctx.fillStyle = p.color;
    ctx.fillRect(p.x - 2.5, p.y - 2.5, 5, 5);
    ctx.restore();
  }
}

function loop() {
  update();
  draw();
  requestAnimationFrame(loop);
}

canvas.addEventListener("mousemove", (e) => {
  const rect = canvas.getBoundingClientRect();
  const scaleX = canvas.width / rect.width;
  paddle.x = (e.clientX - rect.left) * scaleX - paddle.w / 2;
});

canvas.addEventListener("touchmove", (e) => {
  e.preventDefault();
  const rect = canvas.getBoundingClientRect();
  const scaleX = canvas.width / rect.width;
  paddle.x = (e.touches[0].clientX - rect.left) * scaleX - paddle.w / 2;
}, { passive: false });

window.addEventListener("keydown", (e) => {
  if (e.key === "ArrowLeft" || e.key === "a" || e.key === "A") keys.left = true;
  if (e.key === "ArrowRight" || e.key === "d" || e.key === "D") keys.right = true;
  if (e.key === " " && gameState !== "playing") {
    e.preventDefault();
    startNewGame();
  }
});

window.addEventListener("keyup", (e) => {
  if (e.key === "ArrowLeft" || e.key === "a" || e.key === "A") keys.left = false;
  if (e.key === "ArrowRight" || e.key === "d" || e.key === "D") keys.right = false;
});

ui.startBtn.addEventListener("click", startNewGame);
ui.restartBtn.addEventListener("click", startNewGame);
ui.soundBtn.addEventListener("click", () => {
  soundOn = !soundOn;
  ui.soundBtn.textContent = soundOn ? "🔊 Sound: ON" : "🔇 Sound: OFF";
});

async function loadLiveUser(user, silent = false) {
  if (!user) return false;
  if (!silent) ui.lastBrickInfo.textContent = `Loading live contributions for ${user}...`;
  try {
    const res = await fetch(`https://github-contributions-api.jogruber.de/v4/${encodeURIComponent(user)}?y=last`);
    const data = await res.json();
    if (!data.contributions) throw new Error("User not found");
    const levelMap = ["NONE", "FIRST_QUARTILE", "SECOND_QUARTILE", "THIRD_QUARTILE", "FOURTH_QUARTILE"];
    const weeks = [];
    for (let i = 0; i < data.contributions.length; i += 7) {
      weeks.push({
        contributionDays: data.contributions.slice(i, i + 7).map((d) => ({
          date: d.date,
          contributionCount: d.count,
          contributionLevel: levelMap[d.level] || "NONE"
        }))
      });
    }
    calendarData = {
      totalContributions: data.total?.lastYear ?? data.contributions.reduce((s, d) => s + d.count, 0),
      weeks
    };
    if (!silent || gameState !== "playing") {
      buildGridFromCalendar(calendarData);
      resetBallOnPaddle();
    }
    if (!silent) {
      ui.lastBrickInfo.textContent = `Loaded live GitHub grid for ${user}! Press Launch Ball to play.`;
    }
    return true;
  } catch (err) {
    if (!silent) ui.lastBrickInfo.textContent = `Could not load ${user} (${err.message}).`;
    return false;
  }
}

ui.loadUserBtn.addEventListener("click", () => {
  loadLiveUser(ui.userInput.value.trim(), false);
});

(async function init() {
  try {
    const res = await fetch("calendar-data.json");
    calendarData = await res.json();
    buildGridFromCalendar(calendarData);
    resetBallOnPaddle();
  } catch (err) {
    ui.lastBrickInfo.textContent = `Failed to load fallback calendar: ${err.message}`;
  }
  requestAnimationFrame(loop);
  await loadLiveUser(ui.userInput.value.trim(), true);
})();
