
import json
import streamlit as st
from pypdf import PdfReader
from google import genai
from google.genai import types

MODEL = "gemini-3.5-flash-lite"


# -----------------------------
# GEMINI CLIENT
# -----------------------------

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

    return genai.Client(
        api_key=api_key,
        http_options=types.HttpOptions(timeout=120000)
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
        raise RuntimeError(f"Gemini API error: {e}") from e


# -----------------------------
# TEXT EXTRACTION
# -----------------------------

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

        elif file_name.endswith((".png", ".jpg", ".jpeg", ".webp")):
            image_bytes = uploaded_file.getvalue()

            response = get_client().models.generate_content(
                model=MODEL,
                contents=[
                    types.Part.from_bytes(
                        data=image_bytes,
                        mime_type=uploaded_file.type
                    ),
                    "Extract all educational information from this image. "
                    "Preserve headings, definitions, formulas, examples, "
                    "and important details. Return clean structured text."
                ]
            )

            if not response.text:
                raise RuntimeError("No text could be extracted from the image.")

            return response.text.strip()

        else:
            raise ValueError(
                "Unsupported file format. Upload PDF, TXT, MD, PNG, JPG, JPEG, or WEBP."
            )

    except Exception as e:
        raise RuntimeError(f"File extraction failed: {e}") from e


# -----------------------------
# QUESTION GENERATION
# -----------------------------

def make_questions(notes, count=10, difficulty="Medium"):
    prompt = f"""
You are an expert academic examiner.

Create exactly {count} multiple-choice questions based ONLY on the
provided study notes.

Difficulty: {difficulty}

Requirements:
- Four options per question.
- Exactly one correct answer.
- Questions should test understanding, not just memorization.
- Avoid duplicate questions.
- Include a short explanation for each answer.
- Do not introduce information absent from the notes.

Return ONLY valid JSON in this format:

{{
  "questions": [
    {{
      "question": "Question text",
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

    if not questions:
        raise RuntimeError("No questions were generated.")

    for q in questions:
        if (
            not isinstance(q, dict)
            or not q.get("question")
            or not isinstance(q.get("options"), list)
            or len(q["options"]) != 4
            or q.get("answer") not in [0, 1, 2, 3]
        ):
            raise RuntimeError("Gemini generated an invalid question format.")

    return questions[:count]


# -----------------------------
# FLASHCARD GENERATION
# -----------------------------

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

    if not cards:
        raise RuntimeError("No flashcards were generated.")

    return cards[:count]


# -----------------------------
# ASK YOUR NOTES
# -----------------------------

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


# -----------------------------
# SCORING
# -----------------------------

def score(questions, user_answers):
    correct = 0
    results = []

    for i, question in enumerate(questions):
        selected = user_answers[i] if i < len(user_answers) else None
        answer = question["answer"]
        is_correct = selected == answer

        if is_correct:
            correct += 1

        results.append({
            "question": question["question"],
            "selected": selected,
            "correct_answer": answer,
            "is_correct": is_correct,
            "explanation": question.get("explanation", ""),
            "options": question["options"]
        })

    total = len(questions)
    percentage = round((correct / total) * 100, 1) if total else 0

    return {
        "correct": correct,
        "total": total,
        "percentage": percentage,
        "results": results
    }


# -----------------------------
# PERFORMANCE REPORT
# -----------------------------

def make_report(questions, user_answers):
    result = score(questions, user_answers)

    weak_topics_prompt = f"""
Analyze this student's quiz performance.

Return:
1. Three areas the student should revise.
2. Three practical study recommendations.
3. A short performance summary.

Be constructive and specific.

QUIZ RESULTS:
{json.dumps(result, ensure_ascii=False)}
"""

    try:
        report = generate(weak_topics_prompt)
    except Exception:
        report = (
            "Your score is "
            f"{result['percentage']}%. Review the questions you missed "
            "and revise those concepts."
        )

    return {
        **result,
        "report": report
    }
