
import json
import streamlit as st
from pypdf import PdfReader
from google import genai
from google.genai import types

MODEL = "gemini-3.5-flash-lite"


# ==========================================
# GEMINI CLIENT WITH RETRY SUPPORT
# ==========================================

@st.cache_resource
def get_client():
    try:
        api_key = st.secrets.get("GEMINI_API_KEY", "")
    except Exception:
        api_key = ""

    if not api_key:
        raise RuntimeError(
            "GEMINI_API_KEY is missing. Add it in "
            "Streamlit Cloud → Settings → Secrets."
        )

    retry_options = types.HttpRetryOptions(
        attempts=6,
        initial_delay=2.0,
        max_delay=30.0,
        exp_base=2,
        jitter=1.0,
        http_status_codes=[
            408, 429, 500, 502, 503, 504, 529
        ]
    )

    return genai.Client(
        api_key=api_key,
        http_options=types.HttpOptions(
            timeout=120000,
            retry_options=retry_options
        )
    )


def generate(prompt):
    try:
        response = get_client().models.generate_content(
            model=MODEL,
            contents=prompt
        )

        if not response.text:
            raise RuntimeError("Gemini returned an empty response.")

        return response.text.strip()

    except Exception as e:
        if "503" in str(e) or "UNAVAILABLE" in str(e):
            raise RuntimeError(
                "Gemini is temporarily overloaded. "
                "Automatic retries were attempted. "
                "Please try again shortly."
            ) from e

        raise RuntimeError(f"Gemini API error: {e}") from e


def generate_json(prompt):
    try:
        response = get_client().models.generate_content(
            model=MODEL,
            contents=prompt,
            config=types.GenerateContentConfig(
                response_mime_type="application/json"
            )
        )

        if not response.text:
            raise RuntimeError("Gemini returned an empty response.")

        return json.loads(response.text)

    except json.JSONDecodeError as e:
        raise RuntimeError(
            "Gemini returned invalid JSON. Please try again."
        ) from e

    except Exception as e:
        if "503" in str(e) or "UNAVAILABLE" in str(e):
            raise RuntimeError(
                "Gemini is temporarily overloaded. "
                "Automatic retries were attempted. "
                "Please try again shortly."
            ) from e

        raise RuntimeError(f"Gemini API error: {e}") from e


# ==========================================
# TEXT EXTRACTION
# ==========================================

def extract_notes(uploaded_file):
    if uploaded_file is None:
        raise ValueError("Please upload a file first.")

    file_name = uploaded_file.name.lower()

    try:
        if file_name.endswith(".pdf"):
            reader = PdfReader(uploaded_file)
            pages = []

            for page in reader.pages:
                text = page.extract_text() or ""
                if text.strip():
                    pages.append(text)

            extracted = "\n\n".join(pages)

            if not extracted.strip():
                raise ValueError(
                    "No readable text found in this PDF. "
                    "It may be scanned or image-based."
                )

            return extracted

        elif file_name.endswith((".txt", ".md")):
            return uploaded_file.getvalue().decode(
                "utf-8", errors="replace"
            )

        elif file_name.endswith(
            (".png", ".jpg", ".jpeg", ".webp")
        ):
            response = get_client().models.generate_content(
                model=MODEL,
                contents=[
                    types.Part.from_bytes(
                        data=uploaded_file.getvalue(),
                        mime_type=uploaded_file.type
                    ),
                    (
                        "Extract all educational information from this image. "
                        "Preserve headings, definitions, formulas, examples, "
                        "and important details. Return clean structured text."
                    )
                ]
            )

            if not response.text:
                raise RuntimeError(
                    "No text could be extracted from the image."
                )

            return response.text.strip()

        else:
            raise ValueError(
                "Unsupported format. Upload PDF, TXT, MD, PNG, JPG, JPEG, or WEBP."
            )

    except Exception as e:
        raise RuntimeError(f"File extraction failed: {e}") from e


# ==========================================
# QUESTION GENERATION
# ==========================================

def make_questions(notes, count=10, difficulty="Medium"):
    prompt = f"""
You are an expert academic examiner.

Create exactly {count} multiple-choice questions based ONLY
on the supplied study notes.

Difficulty: {difficulty}

Requirements:
- Four options per question.
- Exactly one correct answer.
- Test understanding, not just memorization.
- Avoid duplicate questions.
- Include a short explanation.
- Assign every question a specific topic or concept.
- Keep topic labels short and suitable for a quiz UI.
- Do not introduce information absent from the notes.

Return ONLY valid JSON in this format:

{{
  "questions": [
    {{
      "question": "Question text",
      "topic": "Specific chapter or concept",
      "options": [
        "Option A",
        "Option B",
        "Option C",
        "Option D"
      ],
      "answer": 0,
      "explanation": "Explanation"
    }}
  ]
}}

The answer must be the zero-based index of the correct option.

STUDY NOTES:
{notes[:30000]}
"""

    result = generate_json(prompt)
    questions = result.get("questions", [])

    if not isinstance(questions, list) or not questions:
        raise RuntimeError("No questions were generated.")

    validated_questions = []

    for q in questions:
        if not isinstance(q, dict):
            continue

        if (
            not q.get("question")
            or not isinstance(q.get("options"), list)
            or len(q["options"]) != 4
            or q.get("answer") not in [0, 1, 2, 3]
        ):
            continue

        if not q.get("topic"):
            q["topic"] = "General Concepts"

        if not q.get("explanation"):
            q["explanation"] = (
                "Review your study notes for this concept."
            )

        validated_questions.append(q)

    if not validated_questions:
        raise RuntimeError(
            "Gemini generated questions in an invalid format. "
            "Please try again."
        )

    return validated_questions[:count]


# ==========================================
# FLASHCARD GENERATION
# ==========================================

def make_flashcards(notes, count=12):
    prompt = f"""
Create exactly {count} useful study flashcards from these notes.

Requirements:
- Front: a clear question or key term.
- Back: a concise but accurate explanation.
- Cover important concepts, definitions, formulas, and facts.
- Avoid repetition.
- Use only the supplied notes.

Return ONLY valid JSON:

{{
  "flashcards": [
    {{
      "front": "Question or term",
      "back": "Answer or explanation"
    }}
  ]
}}

NOTES:
{notes[:30000]}
"""

    result = generate_json(prompt)
    cards = result.get("flashcards", [])

    if not isinstance(cards, list) or not cards:
        raise RuntimeError("No flashcards were generated.")

    valid_cards = [
        card for card in cards
        if isinstance(card, dict)
        and card.get("front")
        and card.get("back")
    ]

    if not valid_cards:
        raise RuntimeError(
            "Flashcards were generated in an invalid format."
        )

    return valid_cards[:count]


# ==========================================
# ASK YOUR NOTES
# ==========================================

def answer_from_notes(notes, question):
    prompt = f"""
You are a study assistant.

Answer the student's question using ONLY the supplied notes.

Rules:
- Be clear and accurate.
- Explain difficult concepts simply.
- Use headings or bullet points when useful.
- If the answer is not present in the notes, say so.
- Do not invent facts.

STUDY NOTES:
{notes[:30000]}

STUDENT QUESTION:
{question}
"""

    return generate(prompt)


# ==========================================
# SCORING
# ==========================================

def score(questions, user_answers):
    correct = 0
    results = []

    for i, question in enumerate(questions):
        selected = (
            user_answers[i]
            if i < len(user_answers)
            else None
        )

        answer = question["answer"]
        is_correct = selected == answer

        if is_correct:
            correct += 1

        results.append({
            "question": question["question"],
            "topic": question.get(
                "topic", "General Concepts"
            ),
            "selected": selected,
            "correct_answer": answer,
            "is_correct": is_correct,
            "explanation": question.get(
                "explanation", ""
            ),
            "options": question["options"]
        })

    total = len(questions)
    percentage = (
        round((correct / total) * 100, 1)
        if total else 0
    )

    return {
        "correct": correct,
        "total": total,
        "percentage": percentage,
        "results": results
    }


# ==========================================
# PERFORMANCE REPORT
# ==========================================

def make_report(questions, user_answers):
    result = score(questions, user_answers)

    weak_topics = {}

    for item in result["results"]:
        topic = item["topic"]

        if topic not in weak_topics:
            weak_topics[topic] = {
                "correct": 0,
                "total": 0
            }

        weak_topics[topic]["total"] += 1

        if item["is_correct"]:
            weak_topics[topic]["correct"] += 1

    prompt = f"""
Analyze this student's quiz performance.

Identify:
1. Weak topics that need revision.
2. Strong topics.
3. Three practical study recommendations.
4. A short performance summary.

Be specific and constructive.

QUIZ RESULTS:
{json.dumps(result, ensure_ascii=False)}

TOPIC PERFORMANCE:
{json.dumps(weak_topics, ensure_ascii=False)}
"""

    try:
        report = generate(prompt)
    except Exception:
        report = (
            f"Your score is {result['percentage']}%. "
            "Review the questions you missed and revise those concepts."
        )

    return {
        **result,
        "weak_topics": weak_topics,
        "report": report
    }
