
import json
import streamlit as st
import streamlit.components.v1 as components


def render_study_runner(questions):
    if not questions:
        st.warning("Generate a quiz before starting Study Runner.")
        return

    game_questions = []

    for item in questions:
        options = item.get("options", [])
        answer = item.get("answer", "")

        if not options or answer not in options:
            continue

        game_questions.append({
            "question": str(item.get("question", "")),
            "options": [str(option) for option in options],
            "answer": options.index(answer),
            "explanation": str(item.get("explanation", "")),
            "topic": str(item.get("topic", "General"))
        })

    if not game_questions:
        st.error("No valid questions are available for the game.")
        return

    st.markdown("### 🏃 Knowledge Runner")
    st.caption(
        "Answer questions correctly to collect points. "
        "Wrong answers cost a life. Learn while you play."
    )

    safe_questions = json.dumps(game_questions).replace("</", "<\\/")

    html = """
    <!DOCTYPE html>
    <html>
    <head>
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <style>
        * { box-sizing: border-box; }

        body {
            margin: 0;
            padding: 12px;
            background: #090d1b;
            color: white;
            font-family: Arial, sans-serif;
        }

        .game {
            max-width: 760px;
            margin: auto;
            background: linear-gradient(145deg, #151c35, #101426);
            border: 1px solid #303b61;
            border-radius: 18px;
            padding: 18px;
        }

        .stats {
            display: flex;
            justify-content: space-between;
            gap: 8px;
            flex-wrap: wrap;
            margin-bottom: 18px;
        }

        .stat {
            background: #202a48;
            padding: 10px 14px;
            border-radius: 10px;
            font-size: 14px;
        }

        .track {
            height: 12px;
            background: #293250;
            border-radius: 20px;
            overflow: hidden;
            margin-bottom: 20px;
        }

        .progress {
            height: 100%;
            width: 0%;
            background: linear-gradient(90deg, #7c5cff, #25d9ff);
            transition: width .3s;
        }

        .arena {
            min-height: 110px;
            border-radius: 14px;
            background:
                radial-gradient(circle at 50% 50%, #273c68, #151d35);
            display: flex;
            align-items: center;
            justify-content: center;
            margin-bottom: 18px;
            border: 1px solid #34476e;
        }

        .runner {
            font-size: 48px;
            animation: bounce .7s infinite alternate;
        }

        @keyframes bounce {
            from { transform: translateY(0); }
            to { transform: translateY(-9px); }
        }

        .topic {
            color: #42d9ff;
            font-size: 12px;
            font-weight: bold;
            text-transform: uppercase;
            letter-spacing: 1px;
            margin-bottom: 10px;
        }

        .question {
            font-size: 20px;
            font-weight: bold;
            line-height: 1.45;
            margin-bottom: 18px;
        }

        .options {
            display: grid;
            grid-template-columns: 1fr 1fr;
            gap: 10px;
        }

        button {
            cursor: pointer;
            border: 1px solid #3a4569;
            background: #202a48;
            color: white;
            padding: 14px;
            border-radius: 11px;
            font-size: 14px;
            text-align: left;
            transition: .2s;
        }

        button:hover:not(:disabled) {
            border-color: #8d78ff;
            background: #303b62;
            transform: translateY(-2px);
        }

        button:disabled {
            cursor: default;
            opacity: .8;
        }

        .feedback {
            margin-top: 15px;
            padding: 13px;
            border-radius: 10px;
            display: none;
            line-height: 1.5;
            font-size: 14px;
        }

        .good {
            display: block;
            background: #123a31;
            border: 1px solid #238b6c;
        }

        .bad {
            display: block;
            background: #402329;
            border: 1px solid #a64b5b;
        }

        .next {
            margin-top: 15px;
            width: 100%;
            text-align: center;
            background: #7255ed;
            border: none;
            font-weight: bold;
            display: none;
        }

        .start {
            width: 100%;
            text-align: center;
            background: #7255ed;
            border: none;
            font-weight: bold;
            margin-top: 10px;
        }

        .finish {
            display: none;
            text-align: center;
            padding: 25px 10px;
        }

        .finish h2 {
            font-size: 28px;
        }

        .big {
            font-size: 40px;
            margin: 12px;
        }

        .small {
            color: #aab5d1;
            font-size: 13px;
            line-height: 1.5;
        }

        @media(max-width: 500px) {
            .options { grid-template-columns: 1fr; }
            .question { font-size: 18px; }
            .game { padding: 13px; }
        }
    </style>
    </head>

    <body>
    <div class="game">

        <div class="stats">
            <div class="stat">⭐ Score: <b id="score">0</b></div>
            <div class="stat">❤️ Lives: <b id="lives">3</b></div>
            <div class="stat">📚 Question: <b id="number">0</b></div>
        </div>

        <div class="track">
            <div class="progress" id="progress"></div>
        </div>

        <div id="gameArea">
            <div class="arena">
                <div class="runner">🏃</div>
            </div>

            <div class="topic" id="topic">READY?</div>
            <div class="question" id="question">
                Your knowledge adventure starts here.
            </div>

            <div class="options" id="options"></div>

            <div class="feedback" id="feedback"></div>

            <button class="next" id="next" onclick="nextQuestion()">
                Continue →
            </button>

            <button class="start" id="start" onclick="startGame()">
                START RUNNING →
            </button>
        </div>

        <div class="finish" id="finish">
            <div class="big">🏆</div>
            <h2 id="finishTitle">Run Complete!</h2>
            <div class="big" id="finalScore">0 XP</div>
            <p id="finalText"></p>
            <p class="small" id="finalAccuracy"></p>
            <button class="start" onclick="restartGame()">
                PLAY AGAIN ↻
            </button>
        </div>

    </div>

    <script>
    const questions = QUESTIONS_PLACEHOLDER;

    let current = 0;
    let score = 0;
    let lives = 3;
    let correct = 0;
    let answered = false;
    let finished = false;

    function updateStats() {
        document.getElementById("score").textContent = score;
        document.getElementById("lives").textContent = lives;
        document.getElementById("number").textContent =
            Math.min(current + 1, questions.length);

        document.getElementById("progress").style.width =
            (current / questions.length * 100) + "%";
    }

    function startGame() {
        document.getElementById("start").style.display = "none";
        showQuestion();
    }

    function showQuestion() {
        if (current >= questions.length || lives <= 0) {
            endGame();
            return;
        }

        answered = false;

        const q = questions[current];

        document.getElementById("topic").textContent = q.topic;
        document.getElementById("question").textContent = q.question;
        document.getElementById("feedback").style.display = "none";
        document.getElementById("next").style.display = "none";

        const options = document.getElementById("options");
        options.replaceChildren();

        q.options.forEach((option, index) => {
            const button = document.createElement("button");
            button.textContent = option;
            button.onclick = () => chooseAnswer(index, button);
            options.appendChild(button);
        });

        updateStats();
    }

    function chooseAnswer(index, selectedButton) {
        if (answered || finished) return;

        answered = true;

        const q = questions[current];
        const buttons = document.querySelectorAll("#options button");
        const feedback = document.getElementById("feedback");

        buttons.forEach(button => button.disabled = true);

        if (index === q.answer) {
            score += 100;
            correct++;

            selectedButton.style.borderColor = "#35d6a0";
            selectedButton.style.background = "#14533f";

            feedback.textContent =
                "✅ Correct! +100 points. " + q.explanation;

            feedback.className = "feedback good";
        } else {
            lives--;

            selectedButton.style.borderColor = "#ff657b";
            selectedButton.style.background = "#542b37";

            buttons[q.answer].style.borderColor = "#35d6a0";

            feedback.textContent =
                "❌ Not quite. Correct answer: " +
                q.options[q.answer] + ". " + q.explanation;

            feedback.className = "feedback bad";
        }

        updateStats();

        document.getElementById("next").style.display = "block";

        if (current === questions.length - 1 || lives <= 0) {
            document.getElementById("next").textContent = "FINISH RUN →";
        } else {
            document.getElementById("next").textContent = "CONTINUE →";
        }
    }

    function nextQuestion() {
        if (!answered) return;

        current++;

        if (current >= questions.length || lives <= 0) {
            endGame();
        } else {
            showQuestion();
        }
    }

    function endGame() {
        finished = true;

        document.getElementById("gameArea").style.display = "none";
        document.getElementById("finish").style.display = "block";

        document.getElementById("progress").style.width = "100%";

        const accuracy = questions.length
            ? Math.round(correct / Math.max(current, 1) * 100)
            : 0;

        document.getElementById("finalScore").textContent =
            score + " XP";

        document.getElementById("finishTitle").textContent =
            lives > 0 ? "Run Complete!" : "Run Over!";

        document.getElementById("finalText").textContent =
            correct + " correct answers out of " + current +
            " attempted questions.";

        document.getElementById("finalAccuracy").textContent =
            "Accuracy: " + accuracy + "% · Remaining lives: " + lives;
    }

    function restartGame() {
        current = 0;
        score = 0;
        lives = 3;
        correct = 0;
        answered = false;
        finished = false;

        document.getElementById("gameArea").style.display = "block";
        document.getElementById("finish").style.display = "none";
        document.getElementById("start").style.display = "none";

        updateStats();
        showQuestion();
    }
    </script>
    </body>
    </html>
    """

    html = html.replace("QUESTIONS_PLACEHOLDER", safe_questions)

    components.html(html, height=690, scrolling=False)
