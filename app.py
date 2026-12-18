
import streamlit as st

from quiz_engine import (
    extract_notes,
    make_questions,
    score,
    make_report
)
from study_runner import render_study_runner


# --------------------------------------------------
# PAGE CONFIG
# --------------------------------------------------

st.set_page_config(
    page_title="Cram.exe | AI Study Companion",
    page_icon="🧠",
    layout="wide"
)


# --------------------------------------------------
# CUSTOM DESIGN
# --------------------------------------------------

st.markdown("""
<style>
@import url('https://fonts.googleapis.com/css2?family=DM+Sans:wght@400;500;600;700;800&family=Space+Grotesk:wght@400;500;600;700&display=swap');

:root {
    --bg: #080D19;
    --panel: #111A2C;
    --panel2: #17233A;
    --border: #273650;
    --purple: #A78BFA;
    --cyan: #67E8F9;
    --text: #F1F5F9;
    --muted: #94A3B8;
}

.stApp {
    background:
      radial-gradient(ellipse at 15% 0%, #30205A55, transparent 38%),
      radial-gradient(ellipse at 90% 15%, #164E6350, transparent 35%),
      var(--bg);
    color: var(--text);
    font-family: 'DM Sans', sans-serif;
}

html, body, [class*="css"] {
    font-family: 'DM Sans', sans-serif;
}

.block-container {
    max-width: 1120px;
    padding-top: 2.2rem;
    padding-bottom: 4rem;
}

[data-testid="stSidebar"] {
    background: #0D1526;
    border-right: 1px solid var(--border);
}

[data-testid="stSidebar"] * {
    color: var(--text);
}

h1, h2, h3 {
    font-family: 'Space Grotesk', sans-serif !important;
    letter-spacing: -0.7px;
}

.hero {
    padding: 30px;
    border: 1px solid #394568;
    border-radius: 22px;
    background: linear-gradient(125deg, #1B2340, #142D42 65%, #242044);
    margin: 12px 0 26px 0;
    animation: enter .65s ease-out;
    position: relative;
    overflow: hidden;
}

.hero:after {
    content: "";
    position: absolute;
    width: 230px;
    height: 230px;
    right: -90px;
    top: -110px;
    background: #A78BFA22;
    border-radius: 50%;
    filter: blur(5px);
}

.eyebrow {
    color: #C4B5FD;
    font-size: 11px;
    font-weight: 800;
    letter-spacing: 2px;
}

.hero h1 {
    color: white;
    font-size: clamp(30px, 5vw, 48px);
    margin: 12px 0 8px 0;
}

.hero p {
    color: #C1CBE0;
    font-size: 15px;
}

.panel {
    background: linear-gradient(145deg, #141F34, #10192B);
    border: 1px solid var(--border);
    border-radius: 17px;
    padding: 20px;
    animation: enter .5s ease-out;
}

.metric-card {
    background: #141F34;
    border: 1px solid var(--border);
    border-radius: 15px;
    padding: 17px;
}

.metric-label {
    color: var(--muted);
    font-size: 12px;
    font-weight: 600;
}

.metric-value {
    color: white;
    font-family: 'Space Grotesk', sans-serif;
    font-size: 30px;
    font-weight: 700;
    margin-top: 5px;
}

.section-label {
    color: #C4B5FD;
    font-size: 11px;
    letter-spacing: 1.5px;
    font-weight: 800;
    margin-bottom: 8px;
}

div[data-testid="stFileUploader"] {
    background: #131E32;
    border: 1px dashed #64748B;
    border-radius: 15px;
    padding: 14px;
}

.stTextArea textarea {
    background: #111B2D !important;
    color: white !important;
    border: 1px solid #34445F !important;
    border-radius: 12px !important;
}

.stButton > button,
.stFormSubmitButton > button {
    background: linear-gradient(110deg, #8B5CF6, #6366F1);
    color: white;
    border: 0;
    border-radius: 11px;
    padding: 10px 17px;
    font-weight: 700;
    transition: .2s ease;
}

.stButton > button:hover,
.stFormSubmitButton > button:hover {
    transform: translateY(-2px);
    box-shadow: 0 7px 25px #8B5CF655;
    color: white;
}

.stTabs [data-baseweb="tab-list"] {
    background: #111A2C;
    border: 1px solid var(--border);
    border-radius: 12px;
    padding: 5px;
    gap: 5px;
}

.stTabs [data-baseweb="tab"] {
    border-radius: 9px;
    color: #AEBBD0;
}

.stTabs [aria-selected="true"] {
    background: #283554 !important;
    color: white !important;
}

.stRadio label {
    background: #131E32;
    border: 1px solid #2D3D57;
    border-radius: 10px;
    padding: 9px 12px;
    margin: 4px 0;
    transition: .2s ease;
}

.stRadio label:hover {
    border-color: #A78BFA;
}

div[data-testid="stProgressBar"] > div > div {
    background: linear-gradient(90deg, #8B5CF6, #67E8F9);
}

div[data-testid="stMetric"] {
    background: #141F34;
    border: 1px solid var(--border);
    border-radius: 14px;
    padding: 15px;
}

div[data-testid="stMetricValue"] {
    color: white;
}

hr {
    border-color: #273650;
}

@keyframes enter {
    from {
        opacity: 0;
        transform: translateY(12px);
    }
    to {
        opacity: 1;
        transform: translateY(0);
    }
}

@media (max-width: 640px) {
    .block-container {
        padding: 1rem 1rem 3rem 1rem;
    }

    .hero {
        padding: 22px;
    }
}
</style>
""", unsafe_allow_html=True)


# --------------------------------------------------
# SESSION STATE
# --------------------------------------------------

defaults = {
    "questions": [],
    "answers": {},
    "submitted": False,
    "report": ""
}

for key, value in defaults.items():
    if key not in st.session_state:
        st.session_state[key] = value


# --------------------------------------------------
# SIDEBAR
# --------------------------------------------------

with st.sidebar:
    st.markdown("## 🧠 CRAM.EXE")
    st.caption("AI STUDY COMPANION")
    st.divider()

    st.markdown("### ⚙️ Quiz settings")

    count = st.slider(
        "Number of questions",
        5,
        20,
        10
    )

    st.divider()

    st.markdown("### Your workspace")
    st.caption("Create quizzes from your own study material.")

    if st.button("↻ Reset session", use_container_width=True):
        for key, value in defaults.items():
            st.session_state[key] = value

        st.rerun()

    st.divider()
    st.caption("POWERED BY GEMINI AI")


# --------------------------------------------------
# HERO
# --------------------------------------------------

st.markdown("""
<div class="hero">
    <div class="eyebrow">YOUR PERSONAL AI STUDY SPACE</div>
    <h1>Study smarter.<br>Not harder.</h1>
    <p>
        Turn your notes into intelligent quizzes.
        Discover weak spots. Improve with a targeted revision plan.
    </p>
</div>
""", unsafe_allow_html=True)


# --------------------------------------------------
# NAVIGATION
# --------------------------------------------------

create_tab, quiz_tab, game_tab = st.tabs([
    "✦ CREATE QUIZ",
    "◈ TAKE QUIZ",
    "🎮 STUDY RUNNER"
])


# ==================================================
# TAB 1: CREATE QUIZ
# ==================================================

with create_tab:

    st.markdown("### Build your practice session")
    st.caption("Upload your study material or paste your notes.")

    uploaded = st.file_uploader(
        "Drop your notes here",
        type=["pdf", "png", "jpg", "jpeg"],
        help="Supported: PDF and images"
    )

    pasted = st.text_area(
        "PASTE YOUR NOTES",
        height=180,
        placeholder="Paste your Physics, Chemistry or other study notes here..."
    )

    if uploaded:
        st.success(f"✓ File ready: {uploaded.name}")

    st.markdown("")

    if st.button(
        "✦ Generate my quiz",
        type="primary",
        use_container_width=True
    ):
        try:
            if uploaded is None and not pasted.strip():
                st.warning("Upload a file or paste your notes first.")

            else:
                with st.spinner(
                    "✦ Gemini is analysing your study material..."
                ):
                    source = (
                        extract_notes(uploaded)
                        if uploaded
                        else pasted.strip()
                    )

                    questions = make_questions(source, count)

                    if not questions:
                        st.error(
                            "No questions were generated. Try different notes."
                        )
                    else:
                        st.session_state.questions = questions
                        st.session_state.answers = {}
                        st.session_state.submitted = False
                        st.session_state.report = ""

                        st.success(
                            f"Your quiz is ready! "
                            f"{len(questions)} questions generated."
                        )

        except Exception as e:
            st.error(f"Something went wrong: {e}")

    st.markdown("---")

    st.markdown("#### How it works")

    c1, c2, c3 = st.columns(3)

    with c1:
        st.markdown("""
        <div class="panel">
        <div class="section-label">01 / UPLOAD</div>
        <h3>📚 Your notes</h3>
        <p style="color:#94A3B8;font-size:13px">
        Add your study material.
        </p>
        </div>
        """, unsafe_allow_html=True)

    with c2:
        st.markdown("""
        <div class="panel">
        <div class="section-label">02 / PRACTICE</div>
        <h3>⚡ AI quiz</h3>
        <p style="color:#94A3B8;font-size:13px">
        Answer questions generated from your notes.
        </p>
        </div>
        """, unsafe_allow_html=True)

    with c3:
        st.markdown("""
        <div class="panel">
        <div class="section-label">03 / IMPROVE</div>
        <h3>🎯 Weak spots</h3>
        <p style="color:#94A3B8;font-size:13px">
        Get a targeted revision plan.
        </p>
        </div>
        """, unsafe_allow_html=True)


# ==================================================
# TAB 2: TAKE QUIZ
# ==================================================

with quiz_tab:

    questions = st.session_state.questions

    if not questions:

        st.markdown("""
        <div class="panel">
        <h3>🎯 Your quiz is waiting</h3>
        <p style="color:#94A3B8">
        Create a quiz first. Your questions will appear here.
        </p>
        </div>
        """, unsafe_allow_html=True)

    elif not st.session_state.submitted:

        st.markdown("### Your practice session")

        st.caption(
            f"{len(questions)} questions · Choose one answer per question."
        )

        with st.form("quiz_form"):

            selections = {}

            for i, question in enumerate(questions):

                st.markdown(
                    f"**QUESTION {i + 1:02d} / {len(questions):02d}**"
                )

                st.markdown(
                    f"### {question['question']}"
                )

                st.caption(f"TOPIC: {question['topic']}")

                selections[i] = st.radio(
                    "Choose your answer",
                    question["options"],
                    key=f"quiz_answer_{i}",
                    index=None,
                    label_visibility="collapsed"
                )

                st.divider()

            submit = st.form_submit_button(
                "Submit my answers →",
                type="primary",
                use_container_width=True
            )

        if submit:
            st.session_state.answers = selections
            st.session_state.submitted = True
            st.rerun()

    else:

        result = score(
            questions,
            st.session_state.answers
        )

        st.markdown("### Your performance")
        st.caption("Your quiz results are ready.")

        a, b, c = st.columns(3)

        a.metric(
            "TOTAL SCORE",
            f"{result['correct']}/{result['total']}"
        )

        b.metric(
            "ACCURACY",
            f"{result['accuracy']}%"
        )

        c.metric(
            "TOPICS TESTED",
            len(result["topics"])
        )

        st.progress(result["accuracy"] / 100)

        st.markdown("---")
        st.markdown("### Topic breakdown")

        for topic, data in result["topics"].items():

            st.markdown(f"**{topic}**")

            st.progress(data["accuracy"] / 100)

            st.caption(
                f"{data['correct']}/{data['total']} correct · "
                f"{data['confidence']}"
            )

        st.markdown("---")
        st.markdown("### Answer review")

        for i, detail in enumerate(result["details"]):

            with st.expander(
                f"{'✓' if detail['correct'] else '✗'} "
                f"Question {i + 1}: {detail['question']}"
            ):

                st.write(
                    "Your answer:",
                    detail["your_answer"] or "Not answered"
                )

                st.write(
                    "Correct answer:",
                    detail["correct_answer"]
                )

                st.caption(detail["explanation"])

        st.markdown("---")
        st.markdown("### Your AI revision plan")

        if st.button(
            "✦ Generate my weak-point report",
            type="primary",
            use_container_width=True
        ):
            try:
                with st.spinner(
                    "Gemini is analysing your mistakes..."
                ):
                    st.session_state.report = make_report(result)

            except Exception as e:
                st.error(str(e))

        if st.session_state.report:

            st.markdown(
                '<div class="panel">',
                unsafe_allow_html=True
            )

            st.markdown(st.session_state.report)

            st.markdown(
                '</div>',
                unsafe_allow_html=True
            )

        st.markdown("")

        if st.button(
            "↻ Retake quiz",
            use_container_width=True
        ):
            st.session_state.answers = {}
            st.session_state.submitted = False
            st.session_state.report = ""
            st.rerun()


# ==================================================
# TAB 3: STUDY RUNNER
# ==================================================

with game_tab:

    st.markdown("### 🎮 Study Runner")

    st.caption(
        "Turn your study material into an interactive learning game."
    )

    if not st.session_state.questions:

        st.markdown("""
        <div class="panel">
            <h3>🏃 Ready to run?</h3>
            <p style="color:#94A3B8">
                Generate a quiz from your notes first.
                Your questions will power the game.
            </p>
        </div>
        """, unsafe_allow_html=True)

        st.info(
            "Go to CREATE QUIZ, upload your notes and generate a quiz "
            "to unlock Study Runner."
        )

    else:

        st.markdown(
            f"**{len(st.session_state.questions)} learning questions loaded.**"
        )

        render_study_runner(
            st.session_state.questions
        )


# --------------------------------------------------
# FOOTER
# --------------------------------------------------

st.markdown("---")

st.markdown(
    "<p style='text-align:center;color:#64748B;font-size:11px'>"
    "CRAM.EXE · BUILT TO MAKE LEARNING SMARTER"
    "</p>",
    unsafe_allow_html=True
)
