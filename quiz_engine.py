import io
import json
import re
import streamlit as st
from google import genai
from pypdf import PdfReader
from PIL import Image

MODEL = "gemini-2.5-flash"


def ai():
    key = st.secrets.get("GEMINI_API_KEY", "")
    if not key:
        raise RuntimeError(
            "Add GEMINI_API_KEY in Streamlit app Settings → Secrets."
        )
    return genai.Client(api_key=key)


def parse_json(raw):
    raw = re.sub(
        r"^```(?:json)?|```$",
        "",
        raw.strip(),
        flags=re.I | re.M
    ).strip()

    start = raw.find("{")
    end = raw.rfind("}")

    if start < 0 or end < start:
        raise ValueError("AI returned invalid JSON. Please try again.")

    return json.loads(raw[start:end + 1])


def extract_notes(upload):
    data = upload.getvalue()

    if upload.name.lower().endswith(".pdf"):
        text = "\n".join(
            page.extract_text() or ""
            for page in PdfReader(io.BytesIO(data)).pages
        )

        if not text.strip():
            raise ValueError(
                "This PDF has no extractable text. "
                "Paste its text or upload page images."
            )

        return text[:16000]

    image = Image.open(io.BytesIO(data))

    response = ai().models.generate_content(
        model=MODEL,
        contents=[
            "Extract all readable study notes. "
            "Preserve headings, facts and formulas. Return plain text.",
            image
        ]
    )

    return (response.text or "")[:16000]


def make_questions(notes, number):
    prompt = f"""
Create exactly {number} multiple-choice questions using ONLY these notes.

Return JSON in this format:
{{
  "questions": [
    {{
      "topic": "topic",
      "question": "question",
      "options": ["A", "B", "C", "D"],
      "answer": "exact correct option text",
      "explanation": "short explanation"
    }}
  ]
}}

Rules:
- Exactly four distinct options per question.
- Exactly one correct answer.
- The answer must exactly match one option.
- Avoid ambiguous questions.

NOTES:
{notes[:16000]}
"""

    response = ai().models.generate_content(
        model=MODEL,
        contents=prompt,
        config={"response_mime_type": "application/json"}
    )

    data = parse_json(response.text or "")
    valid = []

    for question in data.get("questions", []):
        required = (
            "topic",
            "question",
            "options",
            "answer",
            "explanation"
        )

        if not all(key in question for key in required):
            continue

        if not isinstance(question["options"], list):
            continue

        if len(question["options"]) != 4:
            continue

        options = [str(option) for option in question["options"]]

        if len(set(options)) != 4:
            continue

        if str(question["answer"]) not in options:
            continue

        valid.append({
            "topic": str(question["topic"]),
            "question": str(question["question"]),
            "options": options,
            "answer": str(question["answer"]),
            "explanation": str(question["explanation"])
        })

    if len(valid) < 3:
        raise ValueError(
            "Not enough valid questions were generated. "
            "Try clearer or shorter notes."
        )

    return valid


def score(questions, answers):
    topics = {}
    details = []
    correct = 0

    for index, question in enumerate(questions):
        given = answers.get(index)
        is_correct = given == question["answer"]
        correct += int(is_correct)

        topic = topics.setdefault(
            question["topic"],
            {
                "correct": 0,
                "total": 0,
                "wrong_questions": []
            }
        )

        topic["total"] += 1

        if is_correct:
            topic["correct"] += 1
        else:
            topic["wrong_questions"].append(
                question["question"]
            )

        details.append({
            "question": question["question"],
            "your_answer": given,
            "correct_answer": question["answer"],
            "explanation": question["explanation"],
            "correct": is_correct
        })

    for topic in topics.values():
        topic["accuracy"] = round(
            100 * topic["correct"] / topic["total"]
        )

        topic["confidence"] = (
            "Low sample" if topic["total"] < 3
            else "Moderate sample" if topic["total"] < 5
            else "Larger sample"
        )

    return {
        "correct": correct,
        "total": len(questions),
        "accuracy": round(100 * correct / len(questions)),
        "topics": topics,
        "details": details
    }


def make_report(result):
    summary = {
        key: {
            "accuracy": value["accuracy"],
            "questions": value["total"],
            "wrong_questions": value["wrong_questions"],
            "sample_note": value["confidence"]
        }
        for key, value in result["topics"].items()
    }

    prompt = f"""
Write a concise, student-friendly weak-point report.

Use these actual quiz results:
{json.dumps(summary)}

Include:
1. Priority topics to revise.
2. Observed errors versus possible misconceptions.
3. A practical 10-minute revision plan with minute allocations.
4. Three self-check questions.

Important:
- Topic conclusions are tentative when fewer than 3 questions tested that topic.
- Do not claim that a student has mastered a topic based on a small sample.
"""

    response = ai().models.generate_content(
        model=MODEL,
        contents=prompt
    )

    return response.text or "Report unavailable."
