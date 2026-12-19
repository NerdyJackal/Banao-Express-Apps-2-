
import streamlit as st
import streamlit.components.v1 as components
from datetime import datetime

from quiz_engine import (
    extract_notes,
    make_questions,
    score,
    make_report,
    make_flashcards,
    answer_from_notes,
)
from study_runner import render_study_runner


# ============================================================
# PAGE CONFIGURATION
# ============================================================

st.set_page_config(
    page_title="Cram.exe | Study smarter",
    page_icon="⚡",
    layout="wide",
    initial_sidebar_state="expanded",
)


# ============================================================
# CUSTOM UI / CSS
# ============================================================

st.markdown(
    """
<style>
@import url('https://fonts.googleapis.com/css2?family=DM+Mono:wght@400;500&family=Manrope:wght@400;500;600;700;800&display=swap');

:root {
    --bg: #080b12;
    --panel: #101622;
    --muted: #91a0b5;
    --text: #edf3fb;
    --accent: #9cff57;
    --cyan: #56d9f5;
    --line: rgba(148,163,184,.16);
}

html, body, [class*="css"] {
    font-family: 'Manrope', sans-serif;
}

.stApp {
    background:
        radial-gradient(circle at 85% 0%, rgba(54,93,139,.18), transparent 28rem),
        radial-gradient(circle at 0% 30%, rgba(65,116,55,.10), transparent 25rem),
        var(--bg);
    color: var(--text);
}

[data-testid="stSidebar"] {
    background: #0c111b;
    border-right: 1px solid var(--line);
}

[data-testid="stHeader"] {
    background: rgba(8,11,18,.75);
}

h1, h2, h3 {
    letter-spacing: -.04em;
}

.hero {
    padding: 1.7rem;
    border: 1px solid rgba(156,255,87,.22);
    border-radius: 22px;
    background: linear-gradient(
        125deg,
        rgba(156,255,87,.10),
        rgba(86,217,245,.05) 55%,
        rgba(16,22,34,.8)
    );
    margin-bottom: 1.2rem;
}

.eyebrow {
    color: var(--accent);
    font-family: 'DM Mono', monospace;
    font-size: .72rem;
    letter-spacing: .14em;
    text-transform: uppercase;
    margin-bottom: .55rem;
}

.hero-title {
    font-size: clamp(2rem, 4vw, 3.2rem);
    font-weight: 800;
    line-height: 1.05;
    margin: 0;
}

.hero-sub {
    color: var(--muted);
    margin-top: .75rem;
    max-width: 48rem;
}

.panel {
    border: 1px solid var(--line);
    background: linear-gradient(
        145deg,
        rgba(21,30,44,.92),
        rgba(13,19,30,.92)
    );
    border-radius: 17px;
    padding: 1.05rem 1.15rem;
    margin-bottom: .8rem;
}

.metric-label {
    color: var(--muted);
    font-family: 'DM Mono', monospace;
    font-size: .68rem;
    text-transform: uppercase;
    letter-spacing: .1em;
}

.metric-value {
    font-size: 1.9rem;
    font-weight: 800;
    margin-top: .15rem;
}

.muted {
    color: var(--muted);
}

.small-note {
    color: var(--muted);
    font-size: .82rem;
}

.tag {
    display: inline-block;
    border: 1px solid rgba(156,255,87,.25);
    color: var(--accent);
    border-radius: 999px;
    padding: .2rem .55rem;
    font-family: 'DM Mono', monospace;
    font-size: .68rem;
}

div.stButton > button,
div.stDownloadButton > button {
    border-radius: 10px;
    border: 1px solid rgba(156,255,87,.30);
    background: rgba(156,255,87,.10);
    color: #eaffdb;
    font-weight: 700;
    min-height: 2.6rem;
    transition: all .2s ease;
}

div.stButton > button:hover,
div.stDownloadButton > button:hover {
    border-color: var(--accent);
    background: rgba(156,255,87,.17);
    color: white;
    transform: translateY(-1px);
}

div[data-baseweb="input"] > div,
div[data-baseweb="select"] > div,
.stTextArea textarea {
    background: #0d1420 !important;
    border-color: var(--line) !important;
    border-radius: 10px !important;
}

[data-testid="stMetric"] {
    background: #111a27;
    border: 1px solid var(--line);
    border-radius: 14px;
    padding: .75rem;
}

hr {
    border-color: var(--line);
}
</style>
""",
    unsafe_allow_html=True,
)


# ============================================================
# SESSION STATE
# ============================================================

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
    "exam_index": 0,
    "exam_answers": {},
    "exam_done": False,
    "exam_run_id": 0,
    "practice_run_id": 0,
    "last_signature": "",
    "flashcard_run_id": 0,
    "ask_history": [],
}

for key, value in DEFAULTS.items():
    if key not in st.session_state:
        st.session_state[key] = value


# ============================================================
# RESET FUNCTIONS
# ============================================================

def reset_exam():
    st.session_state.exam_index = 0
    st.session_state.exam_answers = {}
    st.session_state.exam_done = False
    st.session_state.exam_run_id += 1


def reset_practice():
    st.session_state.answers = {}
    st.session_state.submitted = False
    st.session_state.report = ""
    st.session_state.practice_run_id += 1


def reset_all_learning():
    st.session_state.questions = []
    st.session_state.flashcards = []
    st.session_state.card_index = 0
    st.session_state.history = []
    st.session_state.xp = 0
    st.session_state.completed_sessions = 0
    st.session_state.last_signature = ""
    st.session_state.ask_history = []

    reset_practice()
    reset_exam()


# ============================================================
# HELPER FUNCTIONS
# ============================================================

def safe_score(questions, answers):
    result = score(questions, answers)

    if not isinstance(result, dict):
        raise ValueError("Scoring engine returned invalid data.")

    result.setdefault("correct", 0)
    result.setdefault("total", len(questions))
    result.setdefault("accuracy", 0)
    result.setdefault("topics", {})
    result.setdefault("details", [])

    return result


def add_history(label, result):
    st.session_state.history.append({
        "date": datetime.now().strftime("%d %b %Y, %H:%M"),
        "type": label,
        "correct": int(result.get("correct", 0)),
        "total": int(result.get("total", 0)),
        "accuracy": float(result.get("accuracy", 0)),
    })

    st.session_state.xp += (
        int(result.get("correct", 0)) * 10 + 20
    )

    st.session_state.completed_sessions += 1


def get_question_options(question):
    options = question.get("options", [])

    if not isinstance(options, list):
        return []

    return [str(option) for option in options]


def render_topic_results(result):
    topics = result.get("topics", {})

    if not topics:
        st.info("Topic-level performance is unavailable.")
        return

    st.markdown("#### Topic performance")

    for topic, data in topics.items():
        if not isinstance(data, dict):
            continue

        accuracy = int(data.get("accuracy", 0) or 0)

        st.markdown(
            f"**{topic}** · "
            f"{data.get('correct', 0)}/"
            f"{data.get('total', 0)} · {accuracy}%"
        )

        st.progress(max(0, min(100, accuracy)) / 100)


def render_answer_review(details):
    st.markdown("#### Answer review")

    for index, detail in enumerate(details or [], start=1):
        if not isinstance(detail, dict):
            continue

        correct = bool(detail.get("correct", False))
        icon = "✅" if correct else "❌"

        question = detail.get(
            "question",
            f"Question {index}"
        )

        with st.expander(f"{icon} {index}. {question}"):
            st.write(
                f"**Your answer:** "
                f"{detail.get('your_answer') or 'Not answered'}"
            )

            st.write(
                f"**Correct answer:** "
                f"{detail.get('correct_answer') or 'Unavailable'}"
            )

            explanation = detail.get("explanation")

            if explanation:
                st.info(explanation)


def make_downloadable_report(result, label):
    lines = [
        f"CRAM.EXE — {label.upper()} REPORT",
        f"Generated: {datetime.now().strftime('%d %b %Y, %H:%M')}",
        "",
        f"Score: {result.get('correct', 0)}/{result.get('total', 0)}",
        f"Accuracy: {result.get('accuracy', 0)}%",
        "",
        "TOPIC PERFORMANCE",
    ]

    for topic, data in result.get("topics", {}).items():
        lines.append(
            f"- {topic}: "
            f"{data.get('correct', 0)}/{data.get('total', 0)} "
            f"({data.get('accuracy', 0)}%)"
        )

    lines += ["", "ANSWER REVIEW"]

    for i, detail in enumerate(
        result.get("details", []),
        start=1
    ):
        lines += [
            f"{i}. {detail.get('question', '')}",
            f"Your answer: {detail.get('your_answer') or 'Not answered'}",
            f"Correct answer: {detail.get('correct_answer', '')}",
            f"Explanation: {detail.get('explanation', '')}",
            "",
        ]

    if st.session_state.report:
        lines += [
            "",
            "AI REVISION REPORT",
            st.session_state.report,
        ]

    return "\n".join(lines)


# ============================================================
# SIDEBAR NAVIGATION
# ============================================================

with st.sidebar:

    st.markdown("## ⚡ Cram.exe")
    st.caption("Your personal study command centre")
    st.markdown("---")

    page = st.radio(
        "NAVIGATION",
        [
            "Dashboard",
            "Create & Practice",
            "Flashcards",
            "Exam Simulator",
            "Study Runner",
            "Ask Your Notes",
            "Progress",
        ],
        label_visibility="collapsed",
    )

    st.markdown("---")

    st.markdown(
        f"""
<div class="panel">
    <div class="metric-label">TOTAL XP</div>
    <div class="metric-value">{st.session_state.xp}</div>
    <div class="small-note">
        {st.session_state.completed_sessions}
        completed sessions
    </div>
</div>
""",
        unsafe_allow_html=True,
    )

    if st.session_state.notes:
        st.success(
            f"Source loaded: "
            f"{st.session_state.source_name or 'Your notes'}"
        )
    else:
        st.warning("No study material loaded")


# ============================================================
# MAIN HEADER
# ============================================================

st.markdown(
    """
<div class="hero">
    <div class="eyebrow">
        PERSONAL LEARNING SYSTEM / BUILD 01
    </div>
    <div class="hero-title">
        Study less randomly.<br>
        Learn more deliberately.
    </div>
    <div class="hero-sub">
        Turn your notes into targeted practice, revision cards,
        exam simulations and measurable progress.
    </div>
</div>
""",
    unsafe_allow_html=True,
)


# ============================================================
# DASHBOARD
# ============================================================

if page == "Dashboard":

    st.subheader("Dashboard")

    col1, col2, col3, col4 = st.columns(4)

    col1.metric("Study XP", st.session_state.xp)
    col2.metric("Sessions", st.session_state.completed_sessions)
    col3.metric("Questions", len(st.session_state.questions))
    col4.metric("Flashcards", len(st.session_state.flashcards))

    left, right = st.columns([1.25, 1])

    with left:

        st.markdown("### Learning workspace")

        if st.session_state.notes:

            st.markdown(
                f"""
<div class="panel">
    <div class="metric-label">ACTIVE SOURCE</div>
    <h3>{st.session_state.source_name or "Pasted study notes"}</h3>
    <p class="small-note">
        {len(st.session_state.notes):,} characters loaded
    </p>
    <span class="tag">READY TO STUDY</span>
</div>
""",
                unsafe_allow_html=True,
            )

            st.write(
                "Your source material is ready. "
                "Generate a practice set or create flashcards."
            )

        else:
            st.info(
                "Start by loading your study material "
                "in Create & Practice."
            )

    with right:

        st.markdown("### Quick actions")

        st.markdown("""
- **Create & Practice:** Generate questions.
- **Flashcards:** Revise important concepts.
- **Exam Simulator:** Test your preparation.
- **Study Runner:** Learn through gameplay.
- **Ask Your Notes:** Get explanations.
""")

    if st.session_state.history:

        st.markdown("### Recent activity")

        for item in reversed(st.session_state.history[-5:]):

            st.write(
                f"- **{item['type']}** — "
                f"{item['correct']}/{item['total']} "
                f"({item['accuracy']:.0f}%) · "
                f"{item['date']}"
            )


# ============================================================
# CREATE & PRACTICE
# ============================================================

elif page == "Create & Practice":

    st.subheader("Create & Practice")

    st.write(
        "Upload your notes or paste the material. "
        "Cram.exe will build a targeted question set."
    )

    with st.container(border=True):

        uploaded = st.file_uploader(
            "Upload study material",
            type=["pdf", "txt", "md", "png", "jpg", "jpeg"],
            help="Supported formats: PDF, TXT, Markdown and images.",
        )

        pasted = st.text_area(
            "Or paste your notes here",
            height=190,
            placeholder="Paste textbook notes, a chapter summary, or class material...",
            key="pasted_notes",
        )

        count = st.slider(
            "Number of questions",
            min_value=5,
            max_value=30,
            value=10,
            step=5,
        )

        if st.button(
            "Process material",
            type="primary",
            use_container_width=True,
        ):

            try:

                with st.spinner("Reading and processing your material..."):

                    if uploaded is not None:
                        source = extract_notes(uploaded)
                        source_name = uploaded.name
                    else:
                        source = pasted.strip()
                        source_name = "Pasted notes"

                    if not source or len(source.strip()) < 30:

                        st.error(
                            "Add a file or paste at least "
                            "a few sentences of study material."
                        )

                    else:

                        st.session_state.notes = source[:16000]
                        st.session_state.source_name = source_name

                        st.session_state.questions = []
                        st.session_state.flashcards = []
                        st.session_state.card_index = 0
                        st.session_state.last_signature = ""

                        reset_practice()
                        reset_exam()

                        st.success(
                            f"Loaded {len(source):,} characters "
                            f"from {source_name}."
                        )

            except Exception as exc:
                st.error(f"Could not process this material: {exc}")

    if st.session_state.notes:

        st.markdown("### Generate your practice set")

        st.caption(
            f"Current source: "
            f"{st.session_state.source_name} · "
            f"{len(st.session_state.notes):,} characters"
        )

        if st.button(
            "Generate questions with AI",
            type="primary",
            use_container_width=True,
        ):

            try:

                with st.spinner("Generating and validating questions..."):

                    generated = make_questions(
                        st.session_state.notes,
                        count,
                    )

                if not generated or len(generated) < 3:

                    st.error(
                        "The AI returned too few valid questions. "
                        "Try generating again."
                    )

                else:

                    st.session_state.questions = generated

                    reset_practice()
                    reset_exam()

                    st.session_state.last_signature = ""

                    st.success(
                        f"Generated {len(generated)} questions."
                    )

            except Exception as exc:
                st.error(f"Question generation failed: {exc}")

    # --------------------------------------------------------
    # PRACTICE QUESTIONS
    # --------------------------------------------------------

    if st.session_state.questions:

        st.markdown("---")

        st.markdown(
            f"### Practice set · "
            f"{len(st.session_state.questions)} questions"
        )

        if not st.session_state.submitted:

            with st.form(
                f"practice_form_{st.session_state.practice_run_id}"
            ):

                new_answers = {}

                for i, question in enumerate(
                    st.session_state.questions
                ):

                    st.markdown(
                        f"**Q{i + 1}. "
                        f"{question.get('question', 'Question unavailable')}**"
                    )

                    options = get_question_options(question)

                    if not options:
                        st.warning("This question has no valid options.")
                        continue

                    selected = st.radio(
                        "Choose one answer",
                        options,
                        index=None,
                        key=(
                            f"practice_"
                            f"{st.session_state.practice_run_id}_{i}"
                        ),
                        label_visibility="collapsed",
                    )

                    new_answers[i] = selected

                submitted = st.form_submit_button(
                    "Submit answers",
                    type="primary",
                    use_container_width=True,
                )

            if submitted:

                st.session_state.answers = new_answers
                st.session_state.submitted = True
                st.rerun()

        else:

            try:

                result = safe_score(
                    st.session_state.questions,
                    st.session_state.answers,
                )

                st.markdown("### Your result")

                a, b, c = st.columns(3)

                a.metric(
                    "Correct",
                    f"{result['correct']}/{result['total']}",
                )

                b.metric(
                    "Accuracy",
                    f"{result['accuracy']}%",
                )

                c.metric(
                    "XP earned",
                    int(result["correct"]) * 10 + 20,
                )

                signature = (
                    f"practice:"
                    f"{st.session_state.practice_run_id}:"
                    f"{result['correct']}:"
                    f"{result['accuracy']}"
                )

                if st.session_state.last_signature != signature:
                    add_history("Practice", result)
                    st.session_state.last_signature = signature

                render_topic_results(result)

                render_answer_review(
                    result.get("details", [])
                )

                if st.button(
                    "Generate AI weak-point report",
                    use_container_width=True,
                ):

                    try:

                        with st.spinner("Analysing your weak areas..."):
                            st.session_state.report = make_report(result)

                    except Exception as exc:
                        st.error(f"Could not generate report: {exc}")

                if st.session_state.report:

                    st.markdown("### Your revision report")
                    st.markdown(st.session_state.report)

                st.download_button(
                    "Download practice report",
                    data=make_downloadable_report(result, "Practice"),
                    file_name="cram-exe-practice-report.txt",
                    mime="text/plain",
                    use_container_width=True,
                )

                if st.button(
                    "Retake practice set",
                    type="primary",
                    use_container_width=True,
                ):

                    reset_practice()
                    st.rerun()

            except Exception as exc:
                st.error(f"Could not score this attempt: {exc}")


# ============================================================
# FLASHCARDS
# ============================================================

elif page == "Flashcards":

    st.subheader("AI Flashcards")

    st.write(
        "Generate concise question-and-answer cards "
        "from your loaded notes."
    )

    if not st.session_state.notes:

        st.info(
            "Load study material first in Create & Practice."
        )

    else:

        if st.button(
            "Generate / regenerate flashcards",
            type="primary",
            use_container_width=True,
        ):

            try:

                with st.spinner("Creating flashcards..."):

                    cards = make_flashcards(
                        st.session_state.notes,
                        15,
                    )

                if not cards:

                    st.error(
                        "No flashcards were generated. Try again."
                    )

                else:

                    st.session_state.flashcards = cards
                    st.session_state.card_index = 0
                    st.session_state.flashcard_run_id += 1

                    st.success(
                        f"Created {len(cards)} flashcards."
                    )

            except Exception as exc:
                st.error(f"Flashcard generation failed: {exc}")

    if st.session_state.flashcards:

        cards = st.session_state.flashcards

        index = min(
            st.session_state.card_index,
            len(cards) - 1,
        )

        card = cards[index]

        question = card.get(
            "question",
            card.get("front", "Question"),
        )

        answer = card.get(
            "answer",
            card.get("back", "Answer unavailable"),
        )

        topic = card.get("topic", "General")

        st.progress((index + 1) / len(cards))

        st.caption(
            f"CARD {index + 1} OF {len(cards)} · "
            f"{topic.upper()}"
        )

        with st.container(border=True):

            st.markdown(f"### {question}")

            reveal_key = (
                f"show_card_"
                f"{st.session_state.flashcard_run_id}_{index}"
            )

            if st.button(
                "Reveal answer",
                key=(
                    f"reveal_"
                    f"{st.session_state.flashcard_run_id}_{index}"
                ),
            ):
                st.session_state[reveal_key] = True

            if st.session_state.get(reveal_key, False):

                st.markdown("---")
                st.markdown("**Answer**")
                st.write(answer)

        prev_col, next_col, restart_col = st.columns(3)

        with prev_col:

            if st.button(
                "← Previous",
                disabled=index == 0,
                use_container_width=True,
            ):

                st.session_state.card_index -= 1
                st.rerun()

        with next_col:

            if st.button(
                "Next →",
                disabled=index >= len(cards) - 1,
                use_container_width=True,
            ):

                st.session_state.card_index += 1
                st.rerun()

        with restart_col:

            if st.button(
                "Restart",
                use_container_width=True,
            ):

                st.session_state.card_index = 0
                st.rerun()


# ============================================================
# EXAM SIMULATOR
# ============================================================

elif page == "Exam Simulator":

    st.subheader("Exam Simulator")

    st.write(
        "Attempt your generated questions in a clean, "
        "exam-style interface."
    )

    if not st.session_state.questions:

        st.info(
            "Generate a question set in Create & Practice "
            "before starting an exam."
        )

    else:

        qs = st.session_state.questions
        total = len(qs)

        if not st.session_state.exam_done:

            current = min(
                st.session_state.exam_index,
                total - 1,
            )

            question = qs[current]
            options = get_question_options(question)

            top1, top2 = st.columns([3, 1])

            top1.progress((current + 1) / total)
            top2.markdown(f"**{current + 1} / {total}**")

            st.markdown(
                f"""
<div class="panel">
    <div class="eyebrow">
        EXAM QUESTION {current + 1}
    </div>
    <h3>{question.get('question', 'Question unavailable')}</h3>
</div>
""",
                unsafe_allow_html=True,
            )

            if options:

                saved_answer = (
                    st.session_state.exam_answers.get(current)
                )

                selected_index = (
                    options.index(saved_answer)
                    if saved_answer in options
                    else None
                )

                selected_answer = st.radio(
                    "Select your answer",
                    options,
                    index=selected_index,
                    key=(
                        f"exam_"
                        f"{st.session_state.exam_run_id}_{current}"
                    ),
                )

                st.session_state.exam_answers[current] = selected_answer

            else:
                st.warning("This question has no valid options.")

            back_col, next_col = st.columns(2)

            with back_col:

                if st.button(
                    "← Previous",
                    disabled=current == 0,
                    use_container_width=True,
                ):

                    st.session_state.exam_index -= 1
                    st.rerun()

            with next_col:

                if current < total - 1:

                    if st.button(
                        "Next question →",
                        type="primary",
                        use_container_width=True,
                    ):

                        st.session_state.exam_index += 1
                        st.rerun()

                else:

                    if st.button(
                        "Finish exam",
                        type="primary",
                        use_container_width=True,
                    ):

                        st.session_state.exam_done = True
                        st.rerun()

            st.caption(
                f"{len(st.session_state.exam_answers)} "
                f"of {total} questions answered"
            )

        else:

            try:

                result = safe_score(
                    qs,
                    st.session_state.exam_answers,
                )

                st.markdown("### Exam completed")

                x, y, z = st.columns(3)

                x.metric(
                    "Final score",
                    f"{result['correct']}/{result['total']}",
                )

                y.metric(
                    "Accuracy",
                    f"{result['accuracy']}%",
                )

                z.metric(
                    "XP earned",
                    int(result["correct"]) * 10 + 20,
                )

                signature = (
                    f"exam:"
                    f"{st.session_state.exam_run_id}:"
                    f"{result['correct']}:"
                    f"{result['accuracy']}"
                )

                if st.session_state.last_signature != signature:
                    add_history("Exam", result)
                    st.session_state.last_signature = signature

                render_topic_results(result)

                render_answer_review(
                    result.get("details", [])
                )

                st.download_button(
                    "Download exam report",
                    data=make_downloadable_report(result, "Exam"),
                    file_name="cram-exe-exam-report.txt",
                    mime="text/plain",
                    use_container_width=True,
                )

                if st.button(
                    "Retake exam",
                    type="primary",
                    use_container_width=True,
                ):

                    reset_exam()
                    st.rerun()

            except Exception as exc:
                st.error(f"Could not calculate exam result: {exc}")


# ============================================================
# STUDY RUNNER
# ============================================================

elif page == "Study Runner":

    st.subheader("Study Runner")

    st.write(
        "An arcade-style revision mode that turns "
        "your questions into learning checkpoints."
    )

    if not st.session_state.questions:

        st.info(
            "Generate questions first in Create & Practice. "
            "The game uses those questions."
        )

    else:

        try:

            render_study_runner(
                st.session_state.questions
            )

        except Exception as exc:
            st.error(f"Study Runner could not start: {exc}")


# ============================================================
# ASK YOUR NOTES
# ============================================================

elif page == "Ask Your Notes":

    st.subheader("Ask Your Notes")

    st.write(
        "Ask questions about your uploaded material. "
        "Answers are grounded in your notes."
    )

    if not st.session_state.notes:

        st.info(
            "Load study material first in Create & Practice."
        )

    else:

        prompt = st.text_area(
            "What do you want explained?",
            placeholder=(
                "Explain this concept in simple words, "
                "compare two ideas, or give me an example..."
            ),
            height=110,
            key="ask_prompt",
        )

        if st.button(
            "Ask Cram.exe",
            type="primary",
            use_container_width=True,
        ):

            if len(prompt.strip()) < 3:

                st.warning("Enter a question first.")

            else:

                try:

                    with st.spinner(
                        "Preparing an explanation from your notes..."
                    ):

                        answer = answer_from_notes(
                            st.session_state.notes,
                            prompt.strip(),
                        )

                    st.session_state.ask_history.append({
                        "question": prompt.strip(),
                        "answer": str(answer),
                    })

                except Exception as exc:
                    st.error(f"Could not answer from your notes: {exc}")

        for item in reversed(st.session_state.ask_history):

            with st.expander(
                item["question"],
                expanded=True,
            ):

                st.markdown(item["answer"])


# ============================================================
# PROGRESS ANALYTICS
# ============================================================

elif page == "Progress":

    st.subheader("Performance Analytics")

    history = st.session_state.history

    a, b, c = st.columns(3)

    a.metric("Total XP", st.session_state.xp)

    b.metric(
        "Completed sessions",
        st.session_state.completed_sessions,
    )

    average = (
        sum(item["accuracy"] for item in history) / len(history)
        if history else 0
    )

    c.metric(
        "Average accuracy",
        f"{average:.1f}%",
    )

    if not history:

        st.info(
            "Your performance history will appear here "
            "after you complete a practice set or exam."
        )

    else:

        st.markdown("### Session history")

        try:

            import pandas as pd

            df = pd.DataFrame(history)

            st.dataframe(
                df[
                    [
                        "date",
                        "type",
                        "correct",
                        "total",
                        "accuracy",
                    ]
                ],
                use_container_width=True,
                hide_index=True,
            )

            st.markdown("### Accuracy trend")

            chart_df = df[
                ["date", "accuracy"]
            ].set_index("date")

            st.line_chart(chart_df)

        except Exception:

            for item in history:

                st.write(
                    f"{item['date']} · "
                    f"{item['type']} · "
                    f"{item['correct']}/{item['total']} · "
                    f"{item['accuracy']:.0f}%"
                )

    st.markdown("---")
    st.markdown("### Data controls")

    st.caption(
        "Progress is stored in the current Streamlit session. "
        "It is not a permanent account database."
    )

    if st.button(
        "Clear progress history",
        use_container_width=True,
    ):

        st.session_state.history = []
        st.session_state.xp = 0
        st.session_state.completed_sessions = 0
        st.session_state.last_signature = ""

        st.success("Progress history cleared.")
        st.rerun()

    if st.button(
        "Reset all learning data",
        type="secondary",
        use_container_width=True,
    ):

        reset_all_learning()

        st.success(
            "Learning data reset. Your loaded notes remain available."
        )

        st.rerun()


# ============================================================
# UI SOUND EFFECTS
# ============================================================

components.html(
    """
<script>
(() => {
    try {
        const host = window.parent;
        const doc = host.document;

        // Prevent duplicate listeners across Streamlit reruns.
        if (host.__cramExeSoundInstalled) return;
        host.__cramExeSoundInstalled = true;

        let audioContext = null;
        let lastSoundAt = 0;

        function playSound(kind = "click") {
            const now = Date.now();

            if (now - lastSoundAt < 70) return;
            lastSoundAt = now;

            try {
                const AudioContextClass =
                    host.AudioContext || host.webkitAudioContext;

                if (!AudioContextClass) return;

                if (!audioContext) {
                    audioContext = new AudioContextClass();
                }

                if (audioContext.state === "suspended") {
                    audioContext.resume();
                }

                const oscillator = audioContext.createOscillator();
                const gain = audioContext.createGain();

                const start = audioContext.currentTime;

                oscillator.type = "sine";

                oscillator.frequency.setValueAtTime(
                    kind === "select" ? 720 : 520,
                    start
                );

                oscillator.frequency.exponentialRampToValueAtTime(
                    kind === "select" ? 980 : 760,
                    start + 0.035
                );

                gain.gain.setValueAtTime(0.0001, start);

                gain.gain.exponentialRampToValueAtTime(
                    0.035,
                    start + 0.008
                );

                gain.gain.exponentialRampToValueAtTime(
                    0.0001,
                    start + 0.075
                );

                oscillator.connect(gain);
                gain.connect(audioContext.destination);

                oscillator.start(start);
                oscillator.stop(start + 0.08);

            } catch (error) {
                // Audio must never interrupt the application.
            }
        }

        // Buttons, tabs and interactive controls.
        doc.addEventListener("click", (event) => {

            const target = event.target;

            if (!target || !target.closest) return;

            const control = target.closest(
                "button, [role='radio'], [role='checkbox'], " +
                "[role='switch'], [role='tab']"
            );

            if (control) {
                const role = control.getAttribute("role");

                playSound(
                    role ? "select" : "click"
                );
            }

        }, true);

        // Dropdowns and native form selections.
        doc.addEventListener("change", (event) => {

            const target = event.target;

            if (!target) return;

            if (
                target.matches(
                    "input[type='radio'], " +
                    "input[type='checkbox'], select"
                )
            ) {
                playSound("select");
            }

        }, true);

    } catch (error) {
        // The app remains usable if audio is restricted.
    }
})();
</script>
""",
    height=0,
    width=0,
)


# ============================================================
# FOOTER
# ============================================================

st.markdown("---")

st.markdown(
    """
<div style="
    text-align:center;
    color:#718096;
    font-size:.75rem;
    padding:.5rem 0 1rem;
">
    CRAM.EXE · TURN YOUR NOTES INTO KNOWLEDGE
    · BUILT FOR FOCUSED LEARNING
</div>
""",
    unsafe_allow_html=True,
)
