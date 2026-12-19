
import streamlit as st
from datetime import datetime

from quiz_engine import (
    extract_notes,
    make_questions,
    score,
    make_report,
    make_flashcards,
    answer_from_notes
)
from study_runner import render_study_runner


st.set_page_config(
    page_title="Cram.exe 2.0",
    page_icon="🧠",
    layout="wide"
)


# --------------------------------------------------
# CUSTOM UI
# --------------------------------------------------

st.markdown("""
<style>
@import url('https://fonts.googleapis.com/css2?family=DM+Sans:wght@400;500;600;700;800&family=Space+Grotesk:wght@500;600;700&display=swap');

:root {
    --bg:#080d19;
    --panel:#111a2c;
    --line:#293750;
    --purple:#a78bfa;
    --cyan:#67e8f9;
    --muted:#9aa9c1;
}

.stApp {
    background:
    radial-gradient(ellipse at 12% 0%,#38265b55,transparent 38%),
    radial-gradient(ellipse at 90% 12%,#164e6350,transparent 35%),
    var(--bg);
    color:#f1f5f9;
    font-family:'DM Sans',sans-serif;
}

html,body,[class*="css"] {
    font-family:'DM Sans',sans-serif;
}

.block-container {
    max-width:1180px;
    padding-top:1.7rem;
    padding-bottom:4rem;
}

[data-testid="stSidebar"] {
    background:#0c1425;
    border-right:1px solid var(--line);
}

h1,h2,h3 {
    font-family:'Space Grotesk',sans-serif;
}

.hero {
    padding:30px;
    border:1px solid #394568;
    border-radius:22px;
    background:linear-gradient(125deg,#1b2340,#142d42 65%,#242044);
    margin:8px 0 22px;
}

.hero h1 {
    font-size:clamp(30px,5vw,48px);
    color:white;
    margin:8px 0;
}

.hero p {
    color:#c1cbe0;
    max-width:680px;
}

.eyebrow,.kicker {
    font-size:11px;
    font-weight:800;
    letter-spacing:1.7px;
    color:#c4b5fd;
}

.panel {
    background:linear-gradient(145deg,#141f34,#10192b);
    border:1px solid var(--line);
    border-radius:16px;
    padding:19px;
}

.small-muted {
    color:var(--muted);
    font-size:13px;
}

.stButton>button,
.stFormSubmitButton>button {
    background:linear-gradient(110deg,#8b5cf6,#6366f1);
    color:white;
    border:0;
    border-radius:10px;
    font-weight:700;
    min-height:42px;
}

.stButton>button:hover,
.stFormSubmitButton>button:hover {
    color:white;
    transform:translateY(-1px);
    box-shadow:0 6px 20px #8b5cf644;
}

.stTextArea textarea,
.stTextInput input {
    background:#111b2d!important;
    color:white!important;
    border:1px solid #34445f!important;
    border-radius:10px!important;
}

[data-testid="stFileUploader"] {
    background:#131e32;
    border:1px dashed #64748b;
    border-radius:14px;
    padding:12px;
}

.stTabs [data-baseweb="tab-list"] {
    background:#111a2c;
    border:1px solid var(--line);
    border-radius:12px;
    padding:5px;
}

.stTabs [aria-selected="true"] {
    background:#283554!important;
    color:white!important;
}

div[data-testid="stMetric"] {
    background:#141f34;
    border:1px solid var(--line);
    border-radius:14px;
    padding:13px;
}

div[data-testid="stProgressBar"]>div>div {
    background:linear-gradient(90deg,#8b5cf6,#67e8f9);
}

hr {
    border-color:#293750;
}

@media(max-width:640px) {
    .block-container {
        padding:1rem .8rem 3rem;
    }
    .hero {
        padding:21px;
    }
}
</style>
""", unsafe_allow_html=True)


# --------------------------------------------------
# SESSION STATE
# --------------------------------------------------

DEFAULTS = {
    "notes": "",
    "source_name": "",
    "questions": [],
    "answers": {},
    "submitted": False,
    "report": "",
    "flashcards": [],
    "card_index": 0,
    "history": [],
    "xp": 0,
    "completed_sessions": 0,
    "last_answer": "",

    # Exam simulator
    "exam_index": 0,
    "exam_answers": {},
    "exam_done": False,
    "exam_run_id": 0,

    "last_signature": ""
}

for key, value in DEFAULTS.items():
    if key not in st.session_state:
        st.session_state[key] = value


def reset_exam():
    """Reset exam progress and create a fresh widget-key namespace."""
    st.session_state.exam_index = 0
    st.session_state.exam_answers = {}
    st.session_state.exam_done = False
    st.session_state.exam_run_id += 1


def reset_quiz():
    st.session_state.questions = []
    st.session_state.answers = {}
    st.session_state.submitted = False
    st.session_state.report = ""
    st.session_state.flashcards = []
    st.session_state.card_index = 0

    reset_exam()

    st.session_state.last_signature = ""


def metric_row():
    a, b, c, d = st.columns(4)

    a.metric("XP", st.session_state.xp)
    b.metric("Sessions", st.session_state.completed_sessions)
    c.metric("Questions", len(st.session_state.questions))

    latest = (
        st.session_state.history[-1]["accuracy"]
        if st.session_state.history else 0
    )

    d.metric("Latest score", f"{latest}%")


# --------------------------------------------------
# SIDEBAR
# --------------------------------------------------

with st.sidebar:
    st.markdown("## 🧠 CRAM.EXE")
    st.caption("VERSION 2.0 · AI STUDY SYSTEM")
    st.divider()

    page = st.radio(
        "WORKSPACE",
        [
            "Dashboard",
            "Create & Practice",
            "Flashcards",
            "Exam Simulator",
            "Study Runner",
            "Ask Your Notes",
            "Progress"
        ],
        label_visibility="collapsed"
    )

    st.divider()

    count = st.slider(
        "Quiz question count",
        5, 20, 10
    )

    if st.button("↻ Reset current session", use_container_width=True):
        reset_quiz()
        st.rerun()

    st.caption("POWERED BY GEMINI AI")


# --------------------------------------------------
# HERO
# --------------------------------------------------

st.markdown("""
<div class="hero">
    <div class="eyebrow">
        YOUR PERSONAL AI STUDY SYSTEM · 2.0
    </div>
    <h1>Learn it. Test it.<br>Own it.</h1>
    <p>
        Turn your notes into quizzes, flashcards and focused revision.
        Find weak areas before exam day.
    </p>
</div>
""", unsafe_allow_html=True)


# --------------------------------------------------
# DASHBOARD
# --------------------------------------------------

if page == "Dashboard":

    st.subheader("Your study dashboard")

    metric_row()

    left, right = st.columns([1.35, 1])

    with left:
        st.markdown("""
        <div class="panel">
            <div class="kicker">GET STARTED</div>
            <h3>Build your next study session</h3>
            <p class="small-muted">
                Upload notes and generate intelligent practice material.
            </p>
        </div>
        """, unsafe_allow_html=True)

    with right:
        material = (
            st.session_state.source_name
            if st.session_state.source_name
            else "No notes loaded"
        )

        st.markdown(f"""
        <div class="panel">
            <div class="kicker">CURRENT MATERIAL</div>
            <h3>📚 {material}</h3>
            <p class="small-muted">
                {len(st.session_state.notes):,} characters loaded
            </p>
        </div>
        """, unsafe_allow_html=True)

    st.markdown("### Your toolkit")

    c1, c2, c3 = st.columns(3)

    for col, icon, title, desc in [
        (c1, "🎯", "AI Quizzes", "Practice and review mistakes."),
        (c2, "🃏", "Flashcards", "Improve active recall."),
        (c3, "🏃", "Study Runner", "Learn through gameplay.")
    ]:
        with col:
            st.markdown(f"""
            <div class="panel">
                <h2>{icon}</h2>
                <b>{title}</b>
                <p class="small-muted">{desc}</p>
            </div>
            """, unsafe_allow_html=True)

    if st.session_state.history:
        st.markdown("### Recent performance")

        for item in reversed(st.session_state.history[-5:]):
            st.write(
                f"**{item['date']}** · "
                f"{item['accuracy']}% · "
                f"{item['correct']}/{item['total']} correct"
            )


# --------------------------------------------------
# CREATE AND PRACTICE
# --------------------------------------------------

elif page == "Create & Practice":

    st.subheader("Create a quiz from your notes")

    uploaded = st.file_uploader(
        "Upload study material",
        type=["pdf", "png", "jpg", "jpeg"]
    )

    pasted = st.text_area(
        "Or paste your notes",
        height=170,
        placeholder="Paste your chapter or topic here..."
    )

    if uploaded:
        st.success(f"File ready: {uploaded.name}")

    if st.button(
        "✦ Analyse notes & generate quiz",
        type="primary",
        use_container_width=True
    ):

        try:
            if uploaded is None and not pasted.strip():
                st.warning("Upload a file or paste notes first.")

            else:
                with st.spinner("Gemini is analysing your material..."):

                    source = (
                        extract_notes(uploaded)
                        if uploaded
                        else pasted.strip()
                    )

                    st.session_state.notes = source[:20000]

                    st.session_state.source_name = (
                        uploaded.name if uploaded else "Pasted notes"
                    )

                    qs = make_questions(
                        st.session_state.notes,
                        count
                    )

                    st.session_state.questions = qs
                    st.session_state.answers = {}
                    st.session_state.submitted = False
                    st.session_state.report = ""
                    st.session_state.flashcards = []

                    # Important: reset any previous exam.
                    reset_exam()

                    st.session_state.last_signature = ""

                    st.success(
                        f"{len(qs)} questions generated successfully."
                    )

        except Exception as e:
            st.error(f"Could not generate quiz: {e}")

    questions = st.session_state.questions

    if questions:

        st.divider()
        st.markdown(f"### Practice quiz · {len(questions)} questions")

        if not st.session_state.submitted:

            with st.form("practice_form"):

                selected = {}

                for i, q in enumerate(questions):

                    st.markdown(f"**{i+1:02d}. {q['question']}**")
                    st.caption("TOPIC · " + q["topic"])

                    selected[i] = st.radio(
                        "Choose one",
                        q["options"],
                        key=f"practice_{i}",
                        index=None,
                        label_visibility="collapsed"
                    )

                    st.divider()

                submitted = st.form_submit_button(
                    "Submit answers →",
                    type="primary",
                    use_container_width=True
                )

            if submitted:
                st.session_state.answers = selected
                st.session_state.submitted = True
                st.rerun()

        else:

            result = score(
                questions,
                st.session_state.answers
            )

            st.markdown("### Results")

            a, b, c = st.columns(3)

            a.metric("Score", f"{result['correct']}/{result['total']}")
            b.metric("Accuracy", f"{result['accuracy']}%")
            c.metric("Topics", len(result["topics"]))

            st.progress(result["accuracy"] / 100)

            for topic, data in result["topics"].items():

                st.write(
                    f"**{topic}** · "
                    f"{data['correct']}/{data['total']} · "
                    f"{data['accuracy']}%"
                )

                st.progress(data["accuracy"] / 100)

            st.markdown("### Review your answers")

            for i, d in enumerate(result["details"]):

                with st.expander(
                    f"{'✅' if d['correct'] else '❌'} "
                    f"Question {i+1}: {d['question']}"
                ):

                    st.write(
                        "Your answer:",
                        d["your_answer"] or "Not answered"
                    )

                    st.write("Correct answer:", d["correct_answer"])
                    st.caption(d["explanation"])

            if st.button(
                "Generate targeted revision report",
                type="primary",
                use_container_width=True
            ):

                try:
                    with st.spinner("Finding your weak spots..."):
                        st.session_state.report = make_report(result)

                except Exception as e:
                    st.error(str(e))

            if st.session_state.report:

                st.markdown("### Your revision plan")
                st.markdown(st.session_state.report)

                st.download_button(
                    "⬇ Download revision report",
                    st.session_state.report,
                    file_name="cram_revision_report.txt"
                )

            if st.button("Retake quiz", use_container_width=True):

                st.session_state.answers = {}
                st.session_state.submitted = False
                st.session_state.report = ""

                # Reset practice widget state using a new key namespace.
                st.session_state.practice_run_id = (
                    st.session_state.get("practice_run_id", 0) + 1
                )

                st.rerun()

            signature = (
                f"{result['correct']}:"
                f"{result['total']}:"
                f"{len(questions)}"
            )

            if st.session_state.get("last_signature") != signature:

                st.session_state.last_signature = signature

                st.session_state.history.append({
                    "date": datetime.now().strftime("%d %b %Y %H:%M"),
                    "accuracy": result["accuracy"],
                    "correct": result["correct"],
                    "total": result["total"]
                })

                st.session_state.xp += result["correct"] * 10 + 20
                st.session_state.completed_sessions += 1


# --------------------------------------------------
# FLASHCARDS
# --------------------------------------------------

elif page == "Flashcards":

    st.subheader("Active-recall flashcards")

    if not st.session_state.notes:

        st.info("Load study notes first.")

    else:

        if not st.session_state.flashcards:

            n = st.slider("Number of flashcards", 5, 25, 12)

            if st.button("Generate flashcards", type="primary"):

                try:
                    with st.spinner("Creating flashcards..."):

                        st.session_state.flashcards = make_flashcards(
                            st.session_state.notes, n
                        )

                        st.session_state.card_index = 0
                        st.rerun()

                except Exception as e:
                    st.error(str(e))

        else:

            cards = st.session_state.flashcards
            idx = st.session_state.card_index % len(cards)
            card = cards[idx]

            st.caption(f"CARD {idx+1} / {len(cards)}")
            st.progress((idx + 1) / len(cards))

            st.markdown(f"""
            <div class="panel">
                <div class="kicker">QUESTION</div>
                <h2>{card['front']}</h2>
            </div>
            """, unsafe_allow_html=True)

            with st.expander("Reveal answer"):
                st.markdown(card["back"])

            p, n = st.columns(2)

            with p:
                if st.button("← Previous", use_container_width=True):
                    st.session_state.card_index = (idx - 1) % len(cards)
                    st.rerun()

            with n:
                if st.button(
                    "Next card →",
                    type="primary",
                    use_container_width=True
                ):
                    st.session_state.card_index = (idx + 1) % len(cards)
                    st.rerun()


# --------------------------------------------------
# EXAM SIMULATOR
# --------------------------------------------------

elif page == "Exam Simulator":

    st.subheader("Exam simulator")

    qs = st.session_state.questions

    if not qs:

        st.info("Generate a quiz first.")

    else:

        if st.button(
            "Start / restart exam",
            use_container_width=True
        ):

            reset_exam()
            st.rerun()

        if not st.session_state.exam_done:

            # Protect against an invalid index.
            i = st.session_state.exam_index

            if i >= len(qs):
                i = 0
                st.session_state.exam_index = 0

            q = qs[i]

            # Protect against missing or malformed options.
            options = q.get("options", [])

            if not isinstance(options, list) or not options:

                st.error(
                    f"Question {i+1} has no valid answer options. "
                    "Please generate the quiz again."
                )

            else:

                st.progress((i + 1) / len(qs))
                st.caption(f"QUESTION {i+1} OF {len(qs)}")
                st.markdown(f"## {q['question']}")

                # Get saved answer safely.
                saved_answer = st.session_state.exam_answers.get(i)

                # Only restore the saved answer if it exists
                # in the current question's options.
                selected_index = (
                    options.index(saved_answer)
                    if saved_answer in options
                    else None
                )

                # Unique widget key for each exam attempt.
                # This prevents stale Streamlit widget state
                # from previous exams.
                widget_key = (
                    f"exam_choice_"
                    f"{st.session_state.exam_run_id}_"
                    f"{i}"
                )

                # If a stored widget value is invalid, remove it.
                if widget_key in st.session_state:
                    if st.session_state[widget_key] not in options:
                        del st.session_state[widget_key]

                choice = st.radio(
                    "Select an answer",
                    options,
                    index=selected_index,
                    key=widget_key
                )

                # Keep the selected answer synchronized.
                st.session_state.exam_answers[i] = choice

                x, y = st.columns(2)

                with x:

                    if st.button(
                        "← Previous",
                        disabled=i == 0,
                        use_container_width=True
                    ):

                        st.session_state.exam_index -= 1
                        st.rerun()

                with y:

                    label = (
                        "Finish exam"
                        if i == len(qs) - 1
                        else "Next question →"
                    )

                    if st.button(
                        label,
                        type="primary",
                        use_container_width=True
                    ):

                        if i == len(qs) - 1:

                            st.session_state.exam_done = True

                        else:

                            st.session_state.exam_index += 1

                        st.rerun()

        else:

            st.success("Exam completed!")

            result = score(
                qs,
                st.session_state.exam_answers
            )

            st.metric(
                "Final score",
                f"