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
