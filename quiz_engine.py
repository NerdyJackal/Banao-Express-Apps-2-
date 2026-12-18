
import io
import json
import re

import streamlit as st
from google import genai
from pypdf import PdfReader
from PIL import Image


MODEL = "gemini-3.5-flash-lite"
MAX_NOTES_LENGTH = 20000


# -----------------------------
# GEMINI CLIENT
# -----------------------------

def get_client():
    try:
        api_key = st.secrets.get("GEMINI_API_KEY", "")
    except Exception:
        api_key = ""

    if not api_key:
        raise RuntimeError(
            "GEMINI_API_KEY is missing. Add it in Streamlit Cloud → Settings → Secrets."
        )

    return genai.Client(api_key=api_key)


def generate(prompt):
    response = get_client().models.generate_content(
        model=MODEL,
        contents=prompt
    )

    result = getattr(response, "text", None)

    if not result:
        raise RuntimeError("Gemini returned an empty response. Try again.")

    return result.strip()


def generate_json(prompt):
    response = get_client().models.generate_content(
        model=MODEL,
        contents=prompt,
        config={"response_mime_type": "application/json"}
    )

    raw = getattr(response, "text", "") or ""

    raw = re.sub(r"^```(?:json)?\s*", "", raw.strip())
    raw = re.sub(r"\s*```$", "", raw)

    try:
        return json.loads(raw)
    except json.JSONDecodeError:
        match = re.search(r"\{.*\}", raw, re.DOTALL)

        if not match:
            raise RuntimeError("AI returned invalid JSON. Please try again.")

        try:
            return json.loads(match.group())
        except json.JSONDecodeError:
            raise RuntimeError("Could not process the AI response.")


# -----------------------------
# NOTE EXTRACTION
# -----------------------------

def extract_notes(upload):
    if upload is None:
        raise ValueError("Upload a PDF or image first.")

    data = upload.getvalue()
    filename = upload.name.lower()

    if filename.endswith(".pdf"):
        reader = PdfReader(io.BytesIO(data))

        pages = []

        for page in reader.pages:
            text = page.extract_text() or ""
            if text.strip():
                pages.append(text)

        extracted = "\n\n".join(pages)

        if not extracted.strip():
            raise ValueError(
                "No readable text was found. Your PDF may be scanned. "
                "Try uploading its pages as images."
            )

    else:
        try:
            image = Image.open(io.BytesIO(data)).convert("RGB")
        except Exception:
            raise ValueError("Unsupported file. Upload a PDF, PNG, or JPG.")

        response = get_client().models.generate_content(
            model=MODEL,
            contents=[
                """
                Extract all educational content from this image.

                Preserve:
                - Headings and subheadings
                - Definitions
                - Important facts
                - Formulas and equations
                - Examples
                - Lists and key terminology

                Do not invent missing content.
                Return clean, structured plain text.
                """,
                image
            ]
        )

        extracted = getattr(response, "text", "") or ""

    extracted = extracted.strip()

    if not extracted:
        raise ValueError("No readable content could be extracted.")

    return extracted[:MAX_NOTES_LENGTH]


# -----------------------------
# QUIZ GENERATION
# -----------------------------

def make_questions(notes, number=10):
    if not notes or not notes.strip():
        raise ValueError("Provide study notes first.")

    number = max(3, min(int(number), 30))

    prompt = f"""
    You are an expert school examination question generator.

    Create exactly {number} multiple-choice questions using ONLY
    the educational notes provided below.

    Requirements:
    - Test understanding, not just memorisation.
    - Include a mix of easy, medium and challenging questions.
    - Each question must have exactly four distinct options.
    - Exactly one option must be correct.
    - The answer must match one option exactly.
    - Include a short explanation.
    - Assign a concise topic to every question.
    - Do not introduce facts absent from the notes.

    Return valid JSON in this format:

    {{
      "questions": [
        {{
          "topic": "Topic name",
          "question": "Question text",
          "options": [
            "Option A",
            "Option B",
            "Option C",
            "Option D"
          ],
          "answer": "Correct option text",
          "explanation": "Why this answer is correct"
        }}
      ]
    }}

    STUDY NOTES:
    {notes[:MAX_NOTES_LENGTH]}
    """

    data = generate_json(prompt)
    raw_questions = data.get("questions", [])

    questions = []

    for item in raw_questions:
        if not isinstance(item, dict):
            continue

        question = str(item.get("question", "")).strip()
        options = item.get("options", [])
        answer = str(item.get("answer", "")).strip()

        if not question or not isinstance(options, list):
            continue

        options = [str(option).strip() for option in options]
        options = [option for option in options if option]

        if len(options) != 4 or len(set(options)) != 4:
            continue

        if answer not in options:
            continue

        questions.append({
            "topic": str(item.get("topic", "General")).strip() or "General",
            "question": question,
            "options": options,
            "answer": answer,
            "explanation": str(
                item.get("explanation", "Review your notes for clarification.")
            ).strip()
        })

    if len(questions) < 3:
        raise RuntimeError(
            "The AI could not generate enough valid questions. "
            "Try different or more detailed notes."
        )

    return questions[:number]


# -----------------------------
# FLASHCARD GENERATION
# -----------------------------

def make_flashcards(notes, number=12):
    if not notes or not notes.strip():
        raise ValueError("Provide study notes first.")

    number = max(3, min(int(number), 40))

    prompt = f"""
    Create {number} useful educational flashcards from these notes.

    Requirements:
    - Focus on important definitions, concepts, formulas and facts.
    - Each front should contain one clear question or prompt.
    - Each back should contain a concise but complete answer.
    - Avoid duplicate cards.
    - Use only the supplied notes.

    Return valid JSON:

    {{
      "flashcards": [
        {{
          "front": "Question or concept",
          "back": "Answer or explanation"
        }}
      ]
    }}

    NOTES:
    {notes[:MAX_NOTES_LENGTH]}
    """

    data = generate_json(prompt)
    cards = []

    for item in data.get("flashcards", []):
        if not isinstance(item, dict):
            continue

        front = str(item.get("front", "")).strip()
        back = str(item.get("back", "")).strip()

        if front and back:
            cards.append({
                "front": front,
                "back": back
            })

    if not cards:
        raise RuntimeError("No valid flashcards were generated.")

    return cards[:number]


# -----------------------------
# ASK YOUR NOTES
# -----------------------------

def answer_from_notes(notes, question):
    if not notes or not notes.strip():
        raise ValueError("Upload or provide notes first.")

    if not question or not question.strip():
        raise ValueError("Enter a question first.")

    prompt = f"""
    You are a study assistant. Answer the student's question using
    ONLY the supplied study notes.

    Rules:
    - Do not invent information.
    - If the notes do not contain the answer, clearly say so.
    - Explain difficult concepts in simple student-friendly language.
    - Use short headings or bullet points when helpful.
    - Include relevant formulas when they appear in the notes.

    STUDY NOTES:
    {notes[:MAX_NOTES_LENGTH]}

    STUDENT QUESTION:
    {question.strip()}
    """

    return generate(prompt)


# -----------------------------
# QUIZ SCORING
# -----------------------------

def score(questions, answers):
    total = len(questions)
    correct_count = 0

    topic_stats = {}
    details = []

    for index, question in enumerate(questions):
        topic = question.get("topic", "General")

        if topic not in topic_stats:
            topic_stats[topic] = {
                "correct": 0,
                "total": 0,
                "wrong_questions": []
            }

        given = answers.get(index)
        correct_answer = question.get("answer")

        is_correct = given == correct_answer

        topic_stats[topic]["total"] += 1

        if is_correct:
            correct_count += 1
            topic_stats[topic]["correct"] += 1
        else:
            topic_stats[topic]["wrong_questions"].append(
                question.get("question", "")
            )

        details.append({
            "question": question.get("question", ""),
            "your_answer": given,
            "correct_answer": correct_answer,
            "explanation": question.get("explanation", ""),
            "topic": topic,
            "correct": is_correct
        })

    accuracy = round((correct_count / total) * 100) if total else 0

    for topic, stats in topic_stats.items():
        stats["accuracy"] = round(
            (stats["correct"] / stats["total"]) * 100
        ) if stats["total"] else 0

    return {
        "correct": correct_count,
        "total": total,
        "accuracy": accuracy,
        "topics": topic_stats,
        "details": details
    }


# -----------------------------
# PERFORMANCE REPORT
# -----------------------------

def make_report(result):
    if not result:
        return "No quiz results are available."

    topics = result.get("topics", {})

    topic_summary = []

    for name, stats in topics.items():
        topic_summary.append({
            "topic": name,
            "accuracy": stats.get("accuracy", 0),
            "correct": stats.get("correct", 0),
            "total": stats.get("total", 0),
            "mistakes": stats.get("wrong_questions", [])
        })

    prompt = f"""
    You are an academic performance analyst.

    Create a practical study report from the following quiz results.

    Include:
    1. Overall performance assessment.
    2. Strongest topics.
    3. Weakest topics.
    4. Likely knowledge gaps based on incorrect answers.
    5. A prioritised revision plan.
    6. A realistic 10-minute revision routine.
    7. Three short self-test questions.

    Be specific and actionable.
    Do not claim that a small quiz proves mastery or predicts exam grades.

    RESULTS:
    {json.dumps({
        "correct": result.get("correct", 0),
        "total": result.get("total", 0),
        "accuracy": result.get("accuracy", 0),
        "topics": topic_summary,
        "details": result.get("details", [])
    }, ensure_ascii=False)}
    """

    try:
        return generate(prompt)
    except Exception as error:
        return (
            "Report generation failed. Your quiz score is still available.\n\n"
            f"Error: {error}"
        )
