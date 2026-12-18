
import io
import json
import streamlit as st

from pypdf import PdfReader
from google import genai
from google.genai import types


MODEL = "gemini-3.5-flash-lite"


# ==================================================
# GEMINI CLIENT
# ==================================================

@st.cache_resource
def get_client():

    api_key = st.secrets.get("GEMINI_API_KEY")

    if not api_key:
        raise ValueError(
            "GEMINI_API_KEY is missing from Streamlit secrets."
        )

    retry_options = types.HttpRetryOptions(
        attempts=6,
        initial_delay=2.0,
        max_delay=30.0,
        exp_base=2,
        jitter=1.0,
        http_status_codes=[408, 429, 500, 502, 503, 504, 529]
    )

    return genai.Client(
        api_key=api_key,
        http_options=types.HttpOptions(
            timeout=120000,
            retry_options=retry_options
        )
    )


# ==================================================
# GEMINI GENERATION
# ==================================================

def generate(prompt):

    try:
        client = get_client()

        response = client.models.generate_content(
            model=MODEL,
            contents=prompt
        )

        if not response.text:
            raise ValueError("Gemini returned an empty response.")

        return response.text.strip()

    except Exception as e:

        error = str(e)

        if "503" in error or "UNAVAILABLE" in error:
            raise RuntimeError(
                "Gemini is temporarily overloaded. Try again shortly."
            ) from e

        if "429" in error or "RESOURCE_EXHAUSTED" in error:
            raise RuntimeError(
                "Gemini API quota or rate limit reached. Try again later."
            ) from e

        raise RuntimeError(
            f"Gemini API error: {error}"
        ) from e


def generate_json(prompt):

    raw = generate(prompt)

    raw = raw.replace("```json", "").replace("```", "").strip()

    try:
        return json.loads(raw)

    except json.JSONDecodeError:

        start = raw.find("{")
        end = raw.rfind("}")

        if start == -1 or end == -1:
            raise ValueError(
                "Gemini did not return valid JSON."
            )

        try:
            return json.loads(raw[start:end + 1])

        except json.JSONDecodeError as e:
            raise ValueError(
                "Gemini returned malformed JSON. Please try again."
            ) from e


# ==================================================
# FILE EXTRACTION
# ==================================================

def extract_notes(uploaded_file):

    if uploaded_file is None:
        raise ValueError("Please upload a file first.")

    filename = uploaded_file.name.lower()
    file_bytes = uploaded_file.getvalue()

    if not file_bytes:
        raise ValueError("The uploaded file is empty.")

    # PDF
    if filename.endswith(".pdf"):

        try:
            reader = PdfReader(io.BytesIO(file_bytes))

            if reader.is_encrypted:
                raise ValueError(
                    "This PDF is password protected."
                )

            pages = []

            for page in reader.pages:
                page_text = page.extract_text() or ""

                if page_text.strip():
                    pages.append(page_text)

            extracted = "\n\n".join(pages)

            if not extracted.strip():
                raise ValueError(
                    "No readable text found in this PDF. "
                    "It may contain scanned pages."
                )

            return extracted[:30000]

        except ValueError:
            raise

        except Exception as e:
            raise ValueError(
                f"Could not read PDF: {e}"
            ) from e

    # TXT / MD
    if filename.endswith((".txt", ".md")):

        return file_bytes.decode(
            "utf-8",
            errors="replace"
        )[:30000]

    # Images
    if filename.endswith((".png", ".jpg", ".jpeg", ".webp")):

        extension = "." + filename.rsplit(".", 1)[-1]

        mime_types = {
            ".png": "image/png",
            ".jpg": "image/jpeg",
            ".jpeg": "image/jpeg",
            ".webp": "image/webp"
        }

        try:
            client = get_client()

            response = client.models.generate_content(
                model=MODEL,
                contents=[
                    types.Part.from_bytes(
                        data=file_bytes,
                        mime_type=mime_types[extension]
                    ),
                    """
                    Extract all educational text from this image.
                    Preserve headings, formulas, definitions,
                    equations and important labels.
                    Do not invent missing text.
                    """
                ]
            )

            if not response.text:
                raise ValueError(
                    "No text could be extracted."
                )

            return response.text.strip()[:30000]

        except Exception as e:
            raise ValueError(
                f"Could not extract image text: {e}"
            ) from e

    raise ValueError(
        "Unsupported file type. Upload PDF, TXT, MD, PNG, JPG or WEBP."
    )


# ==================================================
# QUESTION GENERATION
# ==================================================

def make_questions(notes, num_questions=10, difficulty="Medium"):

    if not notes or not notes.strip():
        raise ValueError("No study material was provided.")

    num_questions = max(1, min(int(num_questions), 30))

    prompt = f"""
You are an expert academic examiner.

Create exactly {num_questions} high-quality MCQs.

DIFFICULTY: {difficulty}

RULES:
1. Use only information supported by the notes.
2. Every question must have exactly four options.
3. Exactly one option must be correct.
4. Avoid duplicate questions.
5. Include conceptual and application-based questions.
6. Make incorrect options plausible.
7. Include an explanation.
8. Include the topic tested.
9. The answer must be a zero-based integer:
   0 = first option
   1 = second option
   2 = third option
   3 = fourth option.

RETURN ONLY VALID JSON:

{{
  "questions": [
    {{
      "question": "Question text",
      "topic": "Topic name",
      "options": [
        "Option 1",
        "Option 2",
        "Option 3",
        "Option 4"
      ],
      "answer": 0,
      "explanation": "Explanation"
    }}
  ]
}}

STUDY MATERIAL:
{notes[:30000]}
"""

    data = generate_json(prompt)
    questions = data.get("questions", [])

    if not isinstance(questions, list):
        raise ValueError(
            "Invalid question list returned by Gemini."
        )

    valid_questions = []

    for q in questions:

        if not isinstance(q, dict):
            continue

        question = q.get("question")
        options = q.get("options")
        answer = q.get("answer")

        if not question or not isinstance(options, list):
            continue

        if len(options) != 4:
            continue

        if not all(
            isinstance(option, str) and option.strip()
            for option in options
        ):
            continue

        if isinstance(answer, str):

            if answer in options:
                answer = options.index(answer)

            else:
                try:
                    answer = int(answer)
                except ValueError:
                    continue

        if (
            not isinstance(answer, int)
            or isinstance(answer, bool)
            or answer not in range(4)
        ):
            continue

        valid_questions.append({
            "question": question.strip(),
            "topic": str(
                q.get("topic") or "General Concepts"
            ),
            "options": options,
            "answer": answer,
            "explanation": str(
                q.get("explanation") or
                "Review this concept in your notes."
            )
        })

    if not valid_questions:
        raise ValueError(
            "No valid questions were generated. "
            "Try again or upload clearer notes."
        )

    return valid_questions


# ==================================================
# FLASHCARD GENERATION
# ==================================================

def make_flashcards(notes, num_cards=10):

    if not notes or not notes.strip():
        raise ValueError("No study material was provided.")

    num_cards = max(1, min(int(num_cards), 30))

    prompt = f"""
Create exactly {num_cards} educational flashcards.

RULES:
- Focus on important definitions, concepts and formulas.
- Keep questions concise.
- Make answers accurate and understandable.
- Do not invent information.

RETURN ONLY VALID JSON:

{{
  "flashcards": [
    {{
      "front": "Question or term",
      "back": "Answer or explanation",
      "topic": "Topic name"
    }}
  ]
}}

NOTES:
{notes[:30000]}
"""

    data = generate_json(prompt)
    cards = data.get("flashcards", [])

    if not isinstance(cards, list):
        raise ValueError("Invalid flashcard response.")

    valid_cards = []

    for card in cards:

        if not isinstance(card, dict):
            continue

        front = card.get("front")
        back = card.get("back")

        if not front or not back:
            continue

        valid_cards.append({
            "front": str(front),
            "back": str(back),
            "topic": str(
                card.get("topic") or "General Concepts"
            )
        })

    if not valid_cards:
        raise ValueError("No valid flashcards were generated.")

    return valid_cards


# ==================================================
# ASK YOUR NOTES
# ==================================================

def answer_from_notes(notes, question):

    if not notes or not notes.strip():
        raise ValueError("No study material is available.")

    if not question or not question.strip():
        raise ValueError("Enter a question first.")

    prompt = f"""
You are an academic study assistant.

Answer using ONLY the supplied notes.

RULES:
- Be accurate and educational.
- Explain difficult concepts simply.
- Use examples where useful.
- If the answer is not in the notes, say so.
- Never invent facts.

STUDY NOTES:
{notes[:30000]}

STUDENT QUESTION:
{question}

Provide a clear, structured answer.
"""

    return generate(prompt)


# ==================================================
# QUIZ SCORING
# ==================================================

def score(questions, answers):

    total = len(questions)
    correct = 0

    details = []
    topic_stats = {}

    for i, q in enumerate(questions):

        topic = q.get("topic", "General Concepts")
        options = q.get("options", [])

        correct_answer = q.get(
            "answer",
            q.get("correct_answer", q.get("correct", 0))
        )

        # Get submitted answer
        if isinstance(answers, dict):
            selected = answers.get(i, answers.get(str(i)))

        elif isinstance(answers, list) and i < len(answers):
            selected = answers[i]

        else:
            selected = None

        # Normalize correct answer
        if isinstance(correct_answer, str):

            if correct_answer in options:
                correct_index = options.index(correct_answer)

            else:
                try:
                    correct_index = int(correct_answer)
                except (ValueError, TypeError):
                    correct_index = -1

        elif isinstance(correct_answer, int) and not isinstance(correct_answer, bool):
            correct_index = correct_answer

        else:
            correct_index = -1

        # Normalize submitted answer
        if isinstance(selected, str):

            if selected in options:
                selected_index = options.index(selected)

            else:
                try:
                    selected_index = int(selected)
                except (ValueError, TypeError):
                    selected_index = -1

        elif isinstance(selected, int) and not isinstance(selected, bool):
            selected_index = selected

        else:
            selected_index = -1

        is_correct = (
            selected_index == correct_index
            and correct_index in range(len(options))
        )

        if is_correct:
            correct += 1

        # Initialize topic statistics
        if topic not in topic_stats:

            topic_stats[topic] = {
                "correct": 0,
                "total": 0,
                "accuracy": 0
            }

        topic_stats[topic]["total"] += 1

        if is_correct:
            topic_stats[topic]["correct"] += 1

        # Convert indexes into readable answers
        selected_text = (
            options[selected_index]
            if 0 <= selected_index < len(options)
            else None
        )

        correct_text = (
            options[correct_index]
            if 0 <= correct_index < len(options)
            else str(correct_answer)
        )

        details.append({
            "question": q.get("question", ""),
            "topic": topic,
            "correct": is_correct,
            "is_correct": is_correct,
            "your_answer": selected_text,
            "selected": selected_text,
            "correct_answer": correct_text,
            "explanation": q.get("explanation", "")
        })

    # Calculate topic accuracy
    for data in topic_stats.values():

        data["accuracy"] = round(
            data["correct"] / data["total"] * 100
        ) if data["total"] else 0

    # Calculate overall accuracy
    accuracy = round(
        correct / total * 100
    ) if total else 0

    return {
        "correct": correct,
        "total": total,
        "accuracy": accuracy,
        "topics": topic_stats,
        "details": details
    }


# ==================================================
# PERFORMANCE REPORT
# ==================================================

def make_report(result):

    if not isinstance(result, dict):
        raise ValueError("Invalid quiz result.")

    correct = result.get("correct", 0)
    total = result.get("total", 0)

    accuracy = result.get(
        "accuracy",
        round(correct / total * 100) if total else 0
    )

    topics = result.get("topics", {})

    weak_topics = []
    strong_topics = []

    for topic, stats in topics.items():

        topic_correct = stats.get("correct", 0)
        topic_total = stats.get("total", 0)

        topic_accuracy = stats.get(
            "accuracy",
            round(
                topic_correct / topic_total * 100
            ) if topic_total else 0
        )

        entry = {
            "topic": topic,
            "correct": topic_correct,
            "total": topic_total,
            "accuracy": topic_accuracy
        }

        if topic_accuracy < 60:
            weak_topics.append(entry)

        else:
            strong_topics.append(entry)

    # Build a text report for st.markdown and download_button
    report = [
        "# Cram.exe — Performance Report",
        "",
        f"**Overall score:** {correct}/{total}",
        f"**Overall accuracy:** {accuracy}%",
        "",
        "## Topic Performance",
        ""
    ]

    for topic, stats in topics.items():

        report.append(
            f"- **{topic}:** "
            f"{stats.get('correct', 0)}/"
            f"{stats.get('total', 0)} "
            f"({stats.get('accuracy', 0)}%)"
        )

    report.extend([
        "",
        "## Topics to Revise",
        ""
    ])

    if weak_topics:

        for item in weak_topics:
            report.append(
                f"- **{item['topic']}** — "
                f"{item['accuracy']}% accuracy. "
                "Revise this topic and practise more questions."
            )

    else:
        report.append(
            "No weak topics identified in this quiz."
        )

    report.extend([
        "",
        "## Strong Topics",
        ""
    ])

    if strong_topics:

        for item in strong_topics:
            report.append(
                f"- **{item['topic']}** — "
                f"{item['accuracy']}% accuracy."
            )

    else:
        report.append("No strong topics identified yet.")

    report.extend([
        "",
        "## Recommended Next Steps",
        "",
        "1. Review the topics listed under Topics to Revise.",
        "2. Revisit relevant definitions, formulas and examples.",
        "3. Attempt another quiz using your study notes.",
        "4. Review incorrect answers and their explanations."
    ])

    return "\n".join(report)
