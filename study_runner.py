import streamlit as st
import streamlit.components.v1 as components
import random
import json


def normalize_question(q):
    """Convert supported question formats into one standard format."""
    question = q.get("question") or q.get("text")
    options = q.get("options") or q.get("choices")
    answer = q.get("answer", q.get("correct_answer", q.get("correct")))

    if not question or not isinstance(options, list) or len(options) < 2:
        return None

    if answer is None:
        return None

    if isinstance(answer, str):
        if answer in options:
            answer = options.index(answer)
        else:
            answer = answer.strip().upper()
            if answer in ["A", "B", "C", "D"]:
                answer = ord(answer) - ord("A")
            else:
                try:
                    answer = int(answer)
                except ValueError:
                    return None

    if not isinstance(answer, int) or not (0 <= answer < len(options)):
        return None

    return {
        "question": str(question),
        "options": [str(option) for option in options],
        "answer": answer,
        "explanation": str(q.get("explanation", "")),
        "topic": str(q.get("topic", "General Concepts"))
    }


def render_study_runner(questions):
    st.subheader("⚡ Study Runner")
    st.caption("Dodge obstacles. Collect coins. Master your notes.")

    if not questions:
        st.info("Generate a quiz first to unlock Study Runner.")
        return

    valid_questions = [
        normalized
        for q in questions
        if isinstance(q, dict)
        for normalized in [normalize_question(q)]
        if normalized
    ]

    if not valid_questions:
        st.warning("No usable questions found. Generate a new quiz.")
        return

    # Shuffle questions for a different run each time.
    game_questions = random.sample(valid_questions, len(valid_questions))

    # Safely serialize questions for the game.
    questions_json = json.dumps(game_questions, ensure_ascii=False)
    questions_json = (
        questions_json
        .replace("<", "\\u003c")
        .replace(">", "\\u003e")
        .replace("&", "\\u0026")
    )

    page = r"""
<!DOCTYPE html>
<html>
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1.0">

<style>
* {
    box-sizing: border-box;
}

body {
    margin: 0;
    padding: 0;
    font-family: Arial, Helvetica, sans-serif;
    background: transparent;
    color: white;
}

.game-shell {
    width: 100%;
    max-width: 1050px;
    margin: auto;
    overflow: hidden;
    border-radius: 22px;
    background: #11152c;
    border: 1px solid #343b68;
    box-shadow: 0 15px 45px rgba(0,0,0,.3);
}

.topbar {
    display: flex;
    justify-content: space-between;
    align-items: center;
    gap: 10px;
    padding: 15px 20px;
    background: linear-gradient(100deg, #24265a, #39276d);
}

.logo {
    font-size: 19px;
    font-weight: 900;
    letter-spacing: 1px;
}

.logo span {
    color: #ffd84d;
}

.stats {
    display: flex;
    align-items: center;
    gap: 9px;
    flex-wrap: wrap;
}

.sound-toggle {
    border: 1px solid rgba(255,255,255,.28);
    border-radius: 10px;
    padding: 8px 10px;
    color: white;
    background: rgba(255,255,255,.12);
    font-size: 11px;
    font-weight: 800;
    cursor: pointer;
}

.stat {
    background: rgba(255,255,255,.1);
    padding: 8px 12px;
    border-radius: 10px;
    font-size: 13px;
    font-weight: bold;
}

.game-area {
    position: relative;
    width: 100%;
    background: #8ad9ef;
}

canvas {
    display: block;
    width: 100%;
    height: auto;
}

.overlay {
    position: absolute;
    inset: 0;
    display: flex;
    justify-content: center;
    align-items: center;
    padding: 18px;
    background: rgba(10, 13, 37, .68);
    backdrop-filter: blur(5px);
    z-index: 5;
}

.panel {
    width: min(480px, 100%);
    padding: 25px;
    text-align: center;
    border-radius: 22px;
    background: linear-gradient(145deg, #292d64, #171b3e);
    border: 1px solid rgba(255,255,255,.2);
    box-shadow: 0 15px 50px rgba(0,0,0,.35);
}

.panel h1 {
    margin: 0 0 8px;
    font-size: clamp(25px, 5vw, 38px);
}

.panel p {
    color: #d3d7ff;
    line-height: 1.5;
}

.emoji {
    font-size: 48px;
    margin-bottom: 10px;
}

.game-btn {
    border: none;
    border-radius: 12px;
    padding: 13px 22px;
    margin-top: 12px;
    width: 100%;
    background: linear-gradient(100deg, #ffe15b, #ffad42);
    color: #292044;
    font-size: 16px;
    font-weight: 900;
    cursor: pointer;
    transition: transform .15s, filter .15s;
}

.game-btn:hover {
    transform: translateY(-2px);
    filter: brightness(1.08);
}

.hidden {
    display: none !important;
}

.question-panel {
    max-height: 95%;
    overflow-y: auto;
    text-align: left;
}

.question-tag {
    display: inline-block;
    background: #454a91;
    color: #dce0ff;
    padding: 6px 11px;
    border-radius: 30px;
    font-size: 11px;
    font-weight: bold;
    letter-spacing: 1px;
    margin-bottom: 12px;
}

.question-panel h2 {
    font-size: 21px;
    line-height: 1.4;
    margin: 5px 0 17px;
}

.option-btn {
    display: block;
    width: 100%;
    text-align: left;
    margin: 8px 0;
    padding: 12px 14px;
    border: 1px solid #555b9b;
    border-radius: 11px;
    color: white;
    background: #303667;
    font-size: 14px;
    cursor: pointer;
    transition: .15s;
}

.option-btn:hover {
    background: #454c8e;
    border-color: #a4aaff;
}

.option-btn:disabled {
    cursor: default;
    opacity: .85;
}

.option-btn.correct {
    background: #176d53;
    border-color: #4ce0a5;
}

.option-btn.wrong {
    background: #873d56;
    border-color: #ff789a;
}

.feedback {
    margin-top: 13px;
    padding: 12px;
    border-radius: 10px;
    background: rgba(255,255,255,.1);
    line-height: 1.5;
    font-size: 13px;
}

.controls {
    display: flex;
    justify-content: center;
    align-items: center;
    gap: 12px;
    padding: 13px;
    background: #171b3b;
}

.control-btn {
    width: 65px;
    height: 48px;
    border: 1px solid #6269a8;
    border-radius: 12px;
    color: white;
    background: #303667;
    font-size: 22px;
    font-weight: bold;
    cursor: pointer;
}

.control-btn:active {
    background: #555fc0;
    transform: scale(.96);
}

.hint {
    text-align: center;
    color: #bfc5ee;
    font-size: 12px;
    padding: 0 10px 14px;
    background: #171b3b;
}

@media (max-width: 520px) {
    .topbar {
        padding: 11px;
    }

    .logo {
        font-size: 14px;
    }

    .stat {
        padding: 7px;
        font-size: 11px;
    }

    .panel {
        padding: 18px;
    }

    .question-panel h2 {
        font-size: 17px;
    }
}
</style>
</head>

<body>
<div class="game-shell">

    <div class="topbar">
        <div class="logo">⚡ CRAM<span>.EXE</span></div>

        <div class="stats">
            <div class="stat">⭐ <span id="score">0</span></div>
            <div class="stat">❤️ <span id="lives">3</span></div>
            <div class="stat">🪙 <span id="coins">0</span></div>
            <button class="sound-toggle" id="soundToggle" type="button"
                    aria-label="Toggle sound">🔊 SOUND ON</button>
        </div>
    </div>

    <div class="game-area">
        <canvas id="game" width="900" height="520"></canvas>

        <!-- Start screen -->
        <div class="overlay" id="startScreen">
            <div class="panel">
                <div class="emoji">🏃‍♂️</div>
                <h1>KNOWLEDGE DASH</h1>
                <p>
                    Hit the streets, dodge obstacles and collect coins.
                    Answer knowledge challenges to earn bonus points.
                </p>
                <button class="game-btn" id="startBtn">START RUN ⚡</button>
                <p style="font-size:12px">
                    Use ← → or A / D to switch lanes.
                </p>
            </div>
        </div>

        <!-- Question screen -->
        <div class="overlay hidden" id="questionScreen">
            <div class="panel question-panel">
                <div class="question-tag" id="topic">KNOWLEDGE GATE</div>
                <h2 id="question"></h2>
                <div id="options"></div>
                <div class="feedback hidden" id="feedback"></div>
                <button class="game-btn hidden" id="continueBtn">
                    CONTINUE RUN →
                </button>
            </div>
        </div>

        <!-- Game over screen -->
        <div class="overlay hidden" id="endScreen">
            <div class="panel">
                <div class="emoji">🏁</div>
                <h1 id="endTitle">RUN COMPLETE!</h1>
                <p id="endText"></p>
                <div style="font-size:25px;font-weight:900;color:#ffe15b"
                     id="finalScore"></div>
                <button class="game-btn" id="restartBtn">PLAY AGAIN ↻</button>
            </div>
        </div>
    </div>

    <div class="controls">
        <button class="control-btn" id="leftBtn">←</button>
        <div style="color:#c9ceff;font-size:12px;text-align:center">
            SWITCH LANES<br>AVOID OBSTACLES
        </div>
        <button class="control-btn" id="rightBtn">→</button>
    </div>

    <div class="hint">
        Keyboard: ← → / A D &nbsp; • &nbsp; Mobile: tap the arrows
    </div>

</div>

<script>
const QUESTIONS = __QUESTIONS__;

const canvas = document.getElementById("game");
const ctx = canvas.getContext("2d");

const W = canvas.width;
const H = canvas.height;

const scoreEl = document.getElementById("score");
const livesEl = document.getElementById("lives");
const coinsEl = document.getElementById("coins");

const startScreen = document.getElementById("startScreen");
const questionScreen = document.getElementById("questionScreen");
const endScreen = document.getElementById("endScreen");

const lanes = [330, 450, 570];

let playerLane = 1;
let playerX = lanes[1];
let score = 0;
let lives = 3;
let coins = 0;
let streak = 0;
let distance = 0;

let obstacles = [];
let coinObjects = [];
let particles = [];

let running = false;
let paused = false;
let gameOver = false;

let lastTime = 0;
let obstacleTimer = 0;
let coinTimer = 0;
let challengeTimer = 0;

let questionIndex = 0;
let questionList = [...QUESTIONS];

// ------------------------------------------------------------
// GAME AUDIO — generated with Web Audio; no external files.
// Audio starts after the player presses Start (browser policy).
// ------------------------------------------------------------
let audioContext = null;
let soundEnabled = true;
let musicTimer = null;
let musicStep = 0;

function getAudioContext() {
    if (!soundEnabled) return null;
    const AudioContextClass = window.AudioContext || window.webkitAudioContext;
    if (!AudioContextClass) return null;

    if (!audioContext) audioContext = new AudioContextClass();
    if (audioContext.state === "suspended") audioContext.resume();
    return audioContext;
}

function tone(freq, duration = 0.12, type = "sine", volume = 0.07,
              endFreq = null, delay = 0) {
    const ac = getAudioContext();
    if (!ac) return;

    const start = ac.currentTime + delay;
    const osc = ac.createOscillator();
    const gain = ac.createGain();

    osc.type = type;
    osc.frequency.setValueAtTime(Math.max(30, freq), start);
    if (endFreq !== null) {
        osc.frequency.exponentialRampToValueAtTime(
            Math.max(30, endFreq), start + duration
        );
    }

    gain.gain.setValueAtTime(0.0001, start);
    gain.gain.exponentialRampToValueAtTime(volume, start + 0.012);
    gain.gain.exponentialRampToValueAtTime(0.0001, start + duration);

    osc.connect(gain);
    gain.connect(ac.destination);
    osc.start(start);
    osc.stop(start + duration + 0.025);
}

function playSfx(kind) {
    if (!soundEnabled) return;

    switch (kind) {
        case "start":
            tone(440, .12, "triangle", .06, 660);
            tone(660, .16, "triangle", .06, 880, .11);
            break;
        case "lane":
            tone(330, .055, "sine", .025, 470);
            break;
        case "question":
            tone(520, .10, "triangle", .055, 780);
            tone(780, .13, "triangle", .05, 1040, .10);
            break;
        case "correct":
            tone(523, .13, "triangle", .07, 660);
            tone(659, .13, "triangle", .07, 784, .12);
            tone(784, .20, "triangle", .07, 1046, .24);
            break;
        case "wrong":
            tone(260, .18, "sawtooth", .045, 190);
            tone(185, .22, "triangle", .05, 120, .16);
            break;
        case "coin":
            tone(880, .07, "sine", .055, 1180);
            tone(1320, .10, "sine", .045, 1580, .065);
            break;
        case "hit":
            tone(145, .20, "sawtooth", .065, 65);
            break;
        case "gameover":
            tone(440, .22, "triangle", .06, 330);
            tone(330, .25, "triangle", .06, 220, .22);
            tone(220, .38, "triangle", .06, 110, .47);
            break;
        case "complete":
            tone(523, .14, "triangle", .06, 659);
            tone(659, .14, "triangle", .06, 784, .13);
            tone(784, .14, "triangle", .06, 1046, .26);
            tone(1046, .28, "triangle", .06, 1318, .39);
            break;
    }
}
const musicNotes = [392, 494, 587, 494, 440, 523, 659, 523,
                    392, 494, 587, 698, 659, 587, 494, 440];

function startMusic() {
    if (!soundEnabled || musicTimer !== null) return;
    const ac = getAudioContext();
    if (!ac) return;

    musicStep = 0;
    musicTimer = window.setInterval(() => {
        if (!running || paused || !soundEnabled) return;
        const note = musicNotes[musicStep % musicNotes.length];
        tone(note, .15, "triangle", .018);
        if (musicStep % 4 === 0) {
            tone(note / 2, .20, "sine", .012);
        }
        musicStep++;
    }, 190);
}

function stopMusic() {
    if (musicTimer !== null) {
        window.clearInterval(musicTimer);
        musicTimer = null;
    }
}

function updateSoundButton() {
    const button = document.getElementById("soundToggle");
    if (!button) return;
    button.textContent = soundEnabled ? "🔊 SOUND ON" : "🔇 SOUND OFF";
    button.setAttribute("aria-pressed", soundEnabled ? "true" : "false");
}

document.getElementById("soundToggle").addEventListener("click", () => {
    soundEnabled = !soundEnabled;
    updateSoundButton();

    if (soundEnabled) {
        getAudioContext();
        if (running && !paused) startMusic();
        playSfx("start");
    } else {
        stopMusic();
    }
});

function shuffle(array) {
    return [...array].sort(() => Math.random() - 0.5);
}

function updateHUD() {
    scoreEl.textContent = score;
    livesEl.textContent = lives;
    coinsEl.textContent = coins;
}

function moveLeft() {
    if (running && !paused) {
        const nextLane = Math.max(0, playerLane - 1);
        if (nextLane !== playerLane) playSfx("lane");
        playerLane = nextLane;
    }
}

function moveRight() {
    if (running && !paused) {
        const nextLane = Math.min(2, playerLane + 1);
        if (nextLane !== playerLane) playSfx("lane");
        playerLane = nextLane;
    }
}

document.addEventListener("keydown", e => {
    if (["ArrowLeft", "ArrowRight", " "].includes(e.key)) {
        e.preventDefault();
    }

    if (e.key === "ArrowLeft" || e.key.toLowerCase() === "a") {
        moveLeft();
    }

    if (e.key === "ArrowRight" || e.key.toLowerCase() === "d") {
        moveRight();
    }
});

document.getElementById("leftBtn").onclick = moveLeft;
document.getElementById("rightBtn").onclick = moveRight;

let touchStartX = null;

canvas.addEventListener("touchstart", e => {
    touchStartX = e.touches[0].clientX;
}, {passive:true});

canvas.addEventListener("touchend", e => {
    if (touchStartX === null) return;

    const diff = e.changedTouches[0].clientX - touchStartX;

    if (Math.abs(diff) > 25) {
        if (diff < 0) moveLeft();
        else moveRight();
    }

    touchStartX = null;
}, {passive:true});

function roundedRect(x, y, w, h, r, color) {
    ctx.fillStyle = color;
    ctx.beginPath();
    ctx.roundRect(x, y, w, h, r);
    ctx.fill();
}

function drawBackground(dt) {
    // Sky
    const sky = ctx.createLinearGradient(0, 0, 0, H);
    sky.addColorStop(0, "#74c9f1");
    sky.addColorStop(.55, "#b1eddf");
    sky.addColorStop(1, "#e7f5b0");

    ctx.fillStyle = sky;
    ctx.fillRect(0, 0, W, H);

    // Sun
    ctx.fillStyle = "rgba(255,238,130,.9)";
    ctx.beginPath();
    ctx.arc(760, 85, 48, 0, Math.PI * 2);
    ctx.fill();

    // Clouds
    for (let i = 0; i < 5; i++) {
        const x = ((i * 220 - distance * .18) % 1100 + 1100) % 1100 - 100;
        const y = 55 + (i % 3) * 35;

        ctx.fillStyle = "rgba(255,255,255,.75)";
        ctx.beginPath();
        ctx.arc(x, y, 23, 0, Math.PI * 2);
        ctx.arc(x + 25, y - 10, 30, 0, Math.PI * 2);
        ctx.arc(x + 53, y, 22, 0, Math.PI * 2);
        ctx.fill();
    }

    // Distant hills
    ctx.fillStyle = "#83c99a";
    ctx.beginPath();
    ctx.moveTo(0, 285);
    for (let x = 0; x <= W; x += 30) {
        ctx.lineTo(x, 250 + Math.sin(x * .012) * 25);
    }
    ctx.lineTo(W, H);
    ctx.lineTo(0, H);
    ctx.fill();

    // Side buildings
    for (let i = 0; i < 9; i++) {
        const x = i * 115 - ((distance * .35) % 115);
        const height = 90 + (i % 4) * 25;

        roundedRect(x, 285 - height, 75, height, 7,
            ["#f8a66c", "#9c9de0", "#f3c86d"][i % 3]);

        for (let wx = 0; wx < 3; wx++) {
            for (let wy = 0; wy < 3; wy++) {
                ctx.fillStyle = "rgba(255,255,255,.65)";
                ctx.fillRect(x + 12 + wx * 19, 300 - height + wy * 25, 9, 12);
            }
        }
    }

    // Grass
    ctx.fillStyle = "#50bb7d";
    ctx.fillRect(0, 285, W, H - 285);

    // Road
    ctx.fillStyle = "#41465c";
    ctx.beginPath();
    ctx.moveTo(240, 270);
    ctx.lineTo(660, 270);
    ctx.lineTo(840, H);
    ctx.lineTo(60, H);
    ctx.closePath();
    ctx.fill();

    // Road edges
    ctx.strokeStyle = "#f8d76c";
    ctx.lineWidth = 7;
    ctx.beginPath();
    ctx.moveTo(240, 270);
    ctx.lineTo(60, H);
    ctx.moveTo(660, 270);
    ctx.lineTo(840, H);
    ctx.stroke();

    // Lane markings
    const offset = (distance * 1.3) % 65;

    ctx.strokeStyle = "rgba(255,255,255,.75)";
    ctx.lineWidth = 5;
    ctx.setLineDash([28, 30]);
    ctx.lineDashOffset = -offset;

    ctx.beginPath();
    ctx.moveTo(380, 270);
    ctx.lineTo(320, H);
    ctx.moveTo(520, 270);
    ctx.lineTo(580, H);
    ctx.stroke();

    ctx.setLineDash([]);
}

function drawPlayer(dt) {
    const targetX = lanes[playerLane];
    playerX += (targetX - playerX) * Math.min(1, dt * 12);

    const bounce = running && !paused ? Math.sin(Date.now() * .012) * 5 : 0;
    const x = playerX;
    const y = 420 + bounce;

    // Shadow
    ctx.fillStyle = "rgba(0,0,0,.22)";
    ctx.beginPath();
    ctx.ellipse(x, 475, 31, 9, 0, 0, Math.PI * 2);
    ctx.fill();

    // Legs
    roundedRect(x - 18, y + 15, 14, 34, 7, "#252c55");
    roundedRect(x + 5, y + 15, 14, 34, 7, "#252c55");

    // Shoes
    roundedRect(x - 22, y + 42, 21, 10, 5, "#ffcf4a");
    roundedRect(x + 3, y + 42, 21, 10, 5, "#ffcf4a");

    // Body
    roundedRect(x - 25, y - 25, 50, 47, 14, "#ff754f");

    // Shirt stripe
    roundedRect(x - 4, y - 23, 9, 42, 4, "#ffe06a");

    // Arms
    ctx.strokeStyle = "#d98b65";
    ctx.lineWidth = 10;
    ctx.lineCap = "round";
    ctx.beginPath();
    ctx.moveTo(x - 21, y - 14);
    ctx.lineTo(x - 34, y + 9);
    ctx.moveTo(x + 21, y - 14);
    ctx.lineTo(x + 34, y + 5);
    ctx.stroke();

    // Head
    ctx.fillStyle = "#d99570";
    ctx.beginPath();
    ctx.arc(x, y - 40, 22, 0, Math.PI * 2);
    ctx.fill();

    // Hair
    ctx.fillStyle = "#342a35";
    ctx.beginPath();
    ctx.arc(x, y - 48, 22, Math.PI, Math.PI * 2);
    ctx.fill();
    ctx.fillRect(x - 21, y - 49, 42, 9);

    // Eyes
    ctx.fillStyle = "#25213a";
    ctx.beginPath();
    ctx.arc(x - 7, y - 39, 2.5, 0, Math.PI * 2);
    ctx.arc(x + 7, y - 39, 2.5, 0, Math.PI * 2);
    ctx.fill();
}

function spawnObstacle() {
    const lane = Math.floor(Math.random() * 3);

    obstacles.push({
        lane,
        y: 270,
        type: Math.random() > .5 ? "barrier" : "crate",
        hit: false
    });
}

function spawnCoin() {
    coinObjects.push({
        lane: Math.floor(Math.random() * 3),
        y: 270,
        collected: false
    });
}

function drawObstacle(o) {
    const scale = .35 + (o.y - 270) / 250;
    const x = lanes[o.lane];
    const w = 45 * scale;
    const h = 35 * scale;

    if (o.type === "barrier") {
        roundedRect(x - w / 2, o.y - h, w, h, 6, "#ef5967");
        ctx.fillStyle = "#fff1c4";
        ctx.fillRect(x - w / 2 + 4, o.y - h + 9 * scale, w - 8, 5 * scale);
    } else {
        roundedRect(x - w / 2, o.y - h, w, h, 5, "#b87948");
        ctx.strokeStyle = "#e9bb7b";
        ctx.lineWidth = 3 * scale;
        ctx.strokeRect(x - w / 2 + 4, o.y - h + 4, w - 8, h - 8);
    }
}

function drawCoin(c) {
    const scale = .35 + (c.y - 270) / 250;
    const x = lanes[c.lane];

    ctx.fillStyle = "#ffdb48";
    ctx.beginPath();
    ctx.arc(x, c.y, 13 * scale, 0, Math.PI * 2);
    ctx.fill();

    ctx.strokeStyle = "#fff4a8";
    ctx.lineWidth = 3 * scale;
    ctx.stroke();

    ctx.fillStyle = "#bd8218";
    ctx.font = `bold ${14 * scale}px Arial`;
    ctx.textAlign = "center";
    ctx.fillText("$", x, c.y + 5 * scale);
}

function addParticles(x, y, color) {
    for (let i = 0; i < 9; i++) {
        particles.push({
            x, y,
            vx: (Math.random() - .5) * 180,
            vy: (Math.random() - .8) * 180,
            life: .7,
            color
        });
    }
}
}

function updateParticles(dt) {
    particles.forEach(p => {
        p.x += p.vx * dt;
        p.y += p.vy * dt;
        p.life -= dt;
    });

    particles = particles.filter(p => p.life > 0);

    particles.forEach(p => {
        ctx.globalAlpha = Math.max(0, p.life);
        ctx.fillStyle = p.color;
        ctx.beginPath();
        ctx.arc(p.x, p.y, 4, 0, Math.PI * 2);
        ctx.fill();
    });

    ctx.globalAlpha = 1;
}

function showQuestion() {
    if (questionIndex >= questionList.length) return;

    paused = true;
    playSfx("question");

    const q = questionList[questionIndex];

    document.getElementById("topic").textContent =
        "KNOWLEDGE GATE · " + q.topic;

    document.getElementById("question").textContent = q.question;

    const optionsBox = document.getElementById("options");
    const feedback = document.getElementById("feedback");
    const continueBtn = document.getElementById("continueBtn");

    optionsBox.innerHTML = "";
    feedback.classList.add("hidden");
    continueBtn.classList.add("hidden");

    q.options.forEach((option, index) => {
        const btn = document.createElement("button");
        btn.className = "option-btn";
        btn.textContent = String.fromCharCode(65 + index) + ". " + option;

        btn.onclick = () => answerQuestion(index, q, btn);
        optionsBox.appendChild(btn);
    });

    questionScreen.classList.remove("hidden");
}

function answerQuestion(selected, q, selectedButton) {
    const buttons = document.querySelectorAll(".option-btn");
    buttons.forEach(b => b.disabled = true);

    const correct = selected === q.answer;
    const feedback = document.getElementById("feedback");

    if (correct) {
        playSfx("correct");
        score += 150 + streak * 10;
        streak++;
        feedback.innerHTML = "✨ <b>PERFECT!</b> +150 BONUS POINTS";
        feedback.style.border = "1px solid #4ce0a5";
        selectedButton.classList.add("correct");
        addParticles(playerX, 420, "#ffe15b");
    } else {
        playSfx("wrong");
        lives--;
        streak = 0;
        feedback.innerHTML =
            "❌ <b>NOT QUITE!</b><br>Correct answer: " +
            q.options[q.answer];
        feedback.style.border = "1px solid #ff789a";

        selectedButton.classList.add("wrong");

        if (buttons[q.answer]) {
            buttons[q.answer].classList.add("correct");
        }
    }

    if (q.explanation) {
        feedback.innerHTML += "<br><br>" +
            document.createTextNode(q.explanation).textContent;
    }

    feedback.classList.remove("hidden");
    document.getElementById("continueBtn").classList.remove("hidden");

    updateHUD();
}

document.getElementById("continueBtn").onclick = () => {
    questionIndex++;
    questionScreen.classList.add("hidden");

    if (lives <= 0) {
        finishGame(false);
        return;
    }

    paused = false;
    startMusic();
    challengeTimer = 0;
};

function finishGame(completed) {
    if (gameOver) return;
    running = false;
    paused = true;
    gameOver = true;
    stopMusic();
    playSfx(completed ? "complete" : "gameover");

    document.getElementById("endTitle").textContent =
        completed ? "RUN COMPLETE!" : "GAME OVER!";

    document.getElementById("endText").textContent =
        "You answered " + questionIndex + " knowledge challenges and collected " +
        coins + " coins.";

    document.getElementById("finalScore").textContent =
        "⭐ " + score + " POINTS";

    endScreen.classList.remove("hidden");
}

function update(dt) {
    if (!running || paused) return;

    distance += dt * 100;
    score += Math.floor(dt * 3);

    obstacleTimer += dt;
    coinTimer += dt;
    challengeTimer += dt;

    if (obstacleTimer > 1.25) {
        spawnObstacle();
        obstacleTimer = 0;
    }

    if (coinTimer > .85) {
        spawnCoin();
        coinTimer = 0;
    }

    // Knowledge challenges appear periodically.
    if (challengeTimer > 15 && questionIndex < questionList.length) {
        showQuestion();
        return;
    }

    const speed = 190 + Math.min(distance * .025, 130);

    obstacles.forEach(o => {
        o.y += speed * dt;

        if (!o.hit && o.y > 410 && o.y < 470 &&
            o.lane === playerLane) {

            o.hit = true;
            playSfx("hit");
            lives--;
            streak = 0;
            addParticles(playerX, 435, "#ff667d");
            updateHUD();

            if (lives <= 0) {
                finishGame(false);
            }
        }
    });

    coinObjects.forEach(c => {
        c.y += speed * dt;

        if (!c.collected && c.y > 410 && c.y < 470 &&
            c.lane === playerLane) {

            c.collected = true;
            playSfx("coin");
            coins++;
            score += 25;
            addParticles(lanes[c.lane], c.y, "#ffe15b");
            updateHUD();
        }
    });

    obstacles = obstacles.filter(o => o.y < 560);
    coinObjects = coinObjects.filter(c => c.y < 560 && !c.collected);

    updateHUD();
}

function draw(dt) {
    drawBackground(dt);

    obstacles.forEach(drawObstacle);
    coinObjects.forEach(drawCoin);

    drawPlayer(dt);
    updateParticles(dt);

    // Progress bar
    ctx.fillStyle = "rgba(255,255,255,.25)";
    ctx.fillRect(20, 18, 190, 8);

    ctx.fillStyle = "#ffe15b";
    ctx.fillRect(20, 18, Math.min(190, distance % 1000 / 1000 * 190), 8);

    ctx.fillStyle = "#ffffff";
    ctx.font = "bold 13px Arial";
    ctx.textAlign = "left";
    ctx.fillText("DISTANCE", 20, 43);
}

function gameLoop(timestamp) {
    const dt = Math.min((timestamp - lastTime) / 1000 || 0, .04);
    lastTime = timestamp;

    update(dt);
    draw(dt);

    requestAnimationFrame(gameLoop);
}

function startGame() {
    getAudioContext();
    stopMusic();
    playSfx("start");
    score = 0;
    lives = 3;
    coins = 0;
    streak = 0;
    distance = 0;

    playerLane = 1;
    playerX = lanes[1];

    obstacles = [];
    coinObjects = [];
    particles = [];

    obstacleTimer = 0;
    coinTimer = 0;
    challengeTimer = 0;

    questionIndex = 0;
    questionList = shuffle(QUESTIONS);

    running = true;
    paused = false;
    gameOver = false;
    startMusic();

    updateHUD();

    startScreen.classList.add("hidden");
    endScreen.classList.add("hidden");
    questionScreen.classList.add("hidden");
}

document.getElementById("startBtn").onclick = startGame;
document.getElementById("restartBtn").onclick = startGame;

// Draw the scene before the player starts.
updateSoundButton();
draw(0);
requestAnimationFrame(gameLoop);
</script>

</body>
</html>
"""

    page = page.replace("__QUESTIONS__", questions_json)

    components.html(
        page,
        height=760,
        scrolling=False
    )
