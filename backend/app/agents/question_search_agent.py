"""QuestionSearchAgent — pick the best exam question for a student topic query."""
from __future__ import annotations

import hashlib
from pathlib import Path
from urllib.parse import quote

from app.agents.base import chat_json
from app.agents import test_retrieval_agent

_SYSTEM = """אתה עוזר לסטודנטים למצוא שאלות מבחן לתרגול בקורס מבני נתונים.
קיבלת שאילתת חיפוש של סטודנט ורשימת מועמדים ממבחנים.

כל המועמדים הם תמונות שאלה (question_image).

משימתך:
1. בחר את המועמד המתאים ביותר לשאילתת החיפוש (עברית או אנגלית).
2. question_text — כותרת קצרה בלבד (מספר שאלה), הסטודנט יראה תמונה.
3. אם אין שאלה רלוונטית — found=false.

החזר JSON בלבד:
{
  "found": true/false,
  "candidate_index": <מספר מועמד 1-based>,
  "question_text": "<כותרת קצרה>",
  "is_multiple_choice": true/false,
  "confidence": "high" | "medium" | "low"
}
"""


def make_question_id(
    source_file: str, page: int, question_text: str, *, kind: str = "test"
) -> str:
    raw = f"{kind}|{source_file}|{page}|{question_text}".encode("utf-8")
    return hashlib.sha256(raw).hexdigest()[:16]


def _image_url(topic: str, image_file: str) -> str:
    return (
        f"/api/questions/image?topic={quote(topic, safe='')}"
        f"&file={quote(image_file, safe='')}"
    )


def _image_title(image_file: str, topic: str) -> str:
    stem = Path(image_file).stem.replace("-", "–")
    return f"שאלה {stem} · {topic}"


def run(query: str) -> dict:
    raw = test_retrieval_agent.run(query)
    candidates = [c for c in raw if c.get("kind") == "question_image"]
    if not candidates:
        return {"found": False, "message": "לא נמצאו שאלות מבחן התואמות לחיפוש."}

    image_first = sorted(candidates, key=lambda c: -c.get("score", 0))
    ctx = test_retrieval_agent.format_candidates(image_first)
    result = chat_json(
        _SYSTEM,
        f"שאילתת חיפוש: {query}\n\nמועמדים:\n{ctx}",
        max_tokens=2000,
    )

    if not result.get("found"):
        return {
            "found": False,
            "message": "לא נמצאה שאלת מבחן מתאימה. נסו מילות מפתח אחרות.",
        }

    idx = int(result.get("candidate_index", 1))
    if idx < 1 or idx > len(image_first):
        idx = 1
    ch = image_first[idx - 1]
    image_file = ch.get("image_file") or ch.get("source_file", "")
    topic = ch["topic"]
    caption = (ch.get("caption") or "").strip()
    title = _image_title(image_file, topic)
    hint_context = caption or ch.get("text") or title
    qid = make_question_id(image_file, 0, hint_context, kind="question_image")
    return {
        "found": True,
        "display_mode": "image",
        "question_text": hint_context,
        "question_title": title,
        "image_url": _image_url(topic, image_file),
        "image_file": image_file,
        "source_file": image_file,
        "page": None,
        "topic": topic,
        "question_id": qid,
        "confidence": result.get("confidence", "medium"),
        "is_multiple_choice": bool(result.get("is_multiple_choice")),
        "score": round(ch.get("score", 0.0), 3),
    }
