import streamlit as st
import random


def normalize_question(q):
    """Convert supported question formats into one standard format."""

    question = q.get("question") or q.get("text")
    options = q.get("options") or q.get("choices")

    answer = q.get(
        "answer",
        q.get("correct_answer", q.get("correct"))
    )

    if not question or not isinstance(options, list) or len(options) < 2:
        return None

    if answer is None:
        return None

    # Convert answer text into its option index
    if isinstance(answer, str):
        if answer in options:
            answer = options.index(answer)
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
        "explanation": q.get("explanation", ""),
        "topic": q.get("topic", "General Concepts")
    }


def render_study_runner(questions):

    st.subheader("⚡ Study Runner")
    st.caption("Answer questions quickly. Build your streak and test your knowledge.")

    if not questions:
        st.info("Generate a quiz first to load questions into Study Runner.")
        return

    valid_questions = []

    for q in questions:
        if isinstance(q, dict):
            normalized = normalize_question(q)
            if normalized:
                valid_questions.append(normalized)

    if not valid_questions:
        st.warning(
            "No usable questions found. Generate a new quiz and try again."
        )
        return

    # Initialize game state
    if "runner_questions" not in st.session_state:
        st.session_state.runner_questions = []

    if "runner_index" not in st.session_state:
        st.session_state.runner_index = 0

    if "runner_score" not in st.session_state:
        st.session_state.runner_score = 0

    if "runner_streak" not in st.session_state:
        st.session_state.runner_streak = 0

    if "runner_answered" not in st.session_state:
        st.session_state.runner_answered = False

    if "runner_feedback" not in st.session_state:
        st.session_state.runner_feedback = None

    # Start or restart game
    if not st.session_state.runner_questions:
        st.session_state.runner_questions = random.sample(
            valid_questions,
            len(valid_questions)
        )

    game_questions = st.session_state.runner_questions
    index = st.session_state.runner_index

    if index >= len(game_questions):
        st.success("🏁 Run completed!")

        a, b = st.columns(2)
        a.metric("Score", st.session_state.runner_score)
        b.metric("Best streak", st.session_state.runner_streak)

        if st.button("Play Again", key="runner_again"):
            st.session_state.runner_questions = random.sample(
                valid_questions,
                len(valid_questions)
            )
            st.session_state.runner_index = 0
            st.session_state.runner_score = 0
            st.session_state.runner_streak = 0
            st.session_state.runner_answered = False
            st.session_state.runner_feedback = None
            st.rerun()

        return

    q = game_questions[index]

    st.progress(index / len(game_questions))

    a, b, c = st.columns(3)
    a.metric("Question", f"{index + 1}/{len(game_questions)}")
    b.metric("Score", st.session_state.runner_score)
    c.metric("Streak", st.session_state.runner_streak)

    st.caption("TOPIC · " + q["topic"])
    st.markdown("### " + q["question"])

    if not st.session_state.runner_answered:

        selected = st.radio(
            "Choose your answer:",
            q["options"],
            key=f"runner_choice_{index}"
        )

        if st.button("Submit Answer", key=f"runner_submit_{index}"):
            selected_index = q["options"].index(selected)

            if selected_index == q["answer"]:
                st.session_state.runner_score += 1
                st.session_state.runner_streak += 1
                st.session_state.runner_feedback = "correct"
            else:
                st.session_state.runner_streak = 0
                st.session_state.runner_feedback = "wrong"

            st.session_state.runner_answered = True
            st.rerun()

    else:

        if st.session_state.runner_feedback == "correct":
            st.success("Correct! +1 point")
        else:
            correct_option = q["options"][q["answer"]]
            st.error(f"Incorrect. Correct answer: {correct_option}")

        if q["explanation"]:
            st.info("Explanation: " + q["explanation"])

        if st.button("Next Question →", key=f"runner_next_{index}"):
            st.session_state.runner_index += 1
            st.session_state.runner_answered = False
            st.session_state.runner_feedback = None
            st.rerun()
            
