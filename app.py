import streamlit as st
from quiz_engine import extract_notes, make_questions, score, make_report

st.set_page_config(page_title="Cram.exe", page_icon="🧠", layout="wide")

st.markdown("""
<style>
.stApp {
    background: #0b1020;
    color: #edf2ff;
}
[data-testid="stSidebar"] {
    background: #111a30;
}
.block-container {
    max-width: 1050px;
    padding-top: 2rem;
}
div[data-testid="stMetric"] {
    background: #141f38;
    padding: 14px;
    border: 1px solid #293858;
    border-radius: 14px;
}
.stButton > button {
    border-radius: 10px;
    font-weight: 700;
}
</style>
""", unsafe_allow_html=True)

st.title("Cram.exe")
st.caption("Turn your notes into targeted practice.")

if "questions" not in st.session_state:
    st.session_state.questions = []

if "answers" not in st.session_state:
    st.session_state.answers = {}

if "submitted" not in st.session_state:
    st.session_state.submitted = False

if "report" not in st.session_state:
    st.session_state.report = ""

with st.sidebar:
    st.header("Quiz settings")
    count = st.slider("Number of questions", 5, 20, 10)

    if st.button("Reset session"):
        for key in ("questions", "answers", "submitted", "report"):
            st.session_state.pop(key, None)
        st.rerun()

create, quiz = st.tabs(["1 · Create quiz", "2 · Take quiz"])

with create:
    st.subheader("Create your practice quiz")

    uploaded = st.file_uploader(
        "Upload your notes",
        type=["pdf", "png", "jpg", "jpeg"]
    )

    pasted = st.text_area(
        "Or paste your notes here",
        height=180
    )

    if st.button("Generate quiz", type="primary", use_container_width=True):
        try:
            with st.spinner("Reading notes and creating questions..."):
                source = extract_notes(uploaded) if uploaded else pasted.strip()

                if not source:
                    st.error("Upload a file or paste your notes first.")
                else:
                    st.session_state.questions = make_questions(source, count)
                    st.session_state.answers = {}
                    st.session_state.submitted = False
                    st.session_state.report = ""

                    st.success(
                        f"{len(st.session_state.questions)} questions ready! "
                        "Open the Take quiz tab."
                    )

        except Exception as e:
            st.error(str(e))

with quiz:
    questions = st.session_state.questions

    if not questions:
        st.info("Create a quiz first.")

    elif not st.session_state.submitted:

        with st.form("quiz"):
            selections = {}

            for i, question in enumerate(questions):
                st.markdown(
                    f"**{i + 1}. [{question['topic']}] "
                    f"{question['question']}**"
                )

                selections[i] = st.radio(
                    "Select one answer",
                    question["options"],
                    key=f"answer_{i}",
                    index=None,
                    label_visibility="collapsed"
                )

                st.divider()

            submit = st.form_submit_button(
                "Submit answers",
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

        a, b, c = st.columns(3)

        a.metric(
            "Score",
            f"{result['correct']}/{result['total']}"
        )

        b.metric(
            "Accuracy",
            f"{result['accuracy']}%"
        )

        c.metric(
            "Topics tested",
            len(result["topics"])
        )

        st.progress(result["accuracy"] / 100)

        st.subheader("Answer review")

        for detail in result["details"]:
            st.markdown(f"**{detail['question']}**")

            st.write(
                "Your answer:",
                detail["your_answer"] or "Not answered",
                "· Correct answer:",
                detail["correct_answer"]
            )

            st.caption(detail["explanation"])
            st.divider()

        st.subheader("Your weak-point report")

        if st.button(
            "Generate 10-minute revision plan",
            type="primary"
        ):
            try:
                with st.spinner("Analysing your results..."):
                    st.session_state.report = make_report(result)
            except Exception as e:
                st.error(str(e))

        if st.session_state.report:
            st.markdown(st.session_state.report)

        if st.button("Retake quiz"):
            st.session_state.answers = {}
            st.session_state.submitted = False
            st.rerun()
