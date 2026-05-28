"""SolutionAgent — extract the official answer/solution for a displayed exam question."""
from __future__ import annotations

from pathlib import Path

from app.agents.base import chat_json
from app.agents import solution_retrieval_agent

_SYSTEM = """אתה עוזר לסטודנטים בקורס מבני נתונים.
קיבלת נוסח שאלת מבחן והקטעים הרלוונטיים ממפתח הפתרונות הרשמי.

משימתך:
1. מצא את הפתרון/התשובה הרשמית לשאלה המדויקת הזו בלבד.
2. אם המקור הוא טבלת מפתח תשובות (שאלה 1…N עם סימון X) — החזר רק את התשובה לשאלה המבוקשת (אות/סעיף), לא את כל הטבלה.
3. אם זו שאלת אמריקאית — ציין במפורש את האות/הסעיף הנכון (א/ב/ג/ד).
4. אל תמציא — אם אין פתרון מתאים במקורות, החזר found=false.
5. ב-source_file החזר תמיד "מפתח תשובות" (לא שם קובץ PDF).

החזר JSON בלבד:
{
  "found": true/false,
  "solution_text": "<הפתרון בעברית, קצר וממוקד>",
  "source_file": "מפתח תשובות",
  "page": <מספר עמוד אם ידוע, אחרת null>
}
"""


def _display_source(name: str | None) -> str | None:
    if not name:
        return None
    if name.lower().endswith(".pdf"):
        return "מפתח תשובות"
    return name


def run(
    question_text: str,
    topic: str | None = None,
    *,
    image_file: str | None = None,
) -> dict:
    if not solution_retrieval_agent.index_ready():
        return {
            "found": False,
            "message": (
                "מפתח פתרונות לא מוכן. העלו קובץ פתרונות ל-"
                "backend/data/test_materials/_solutions/<שם-מבחן>/ והריצו אינדוקס מחדש."
            ),
        }

    prompt_q = question_text.strip()
    if image_file:
        stem = Path(image_file).stem
        prompt_q = f"{prompt_q}\n(מספר שאלה מתוך תמונה: {stem})"

    candidates = solution_retrieval_agent.run(prompt_q, topic=topic)
    if not candidates:
        return {
            "found": False,
            "message": "לא נמצא פתרון רשמי לשאלה זו. ודאו שקובץ הפתרונות קיים ב-_solutions/.",
        }

    ctx = solution_retrieval_agent.format_candidates(candidates)
    result = chat_json(
        _SYSTEM,
        f"שאלה:\n{prompt_q}\n\nמקורות פתרון:\n{ctx}",
        max_tokens=1500,
    )

    if not result.get("found"):
        return {
            "found": False,
            "message": "לא נמצא פתרון רשמי לשאלה זו במפתח הפתרונות.",
        }

    solution_text = (result.get("solution_text") or "").strip()
    if not solution_text:
        return {"found": False, "message": "לא נמצא פתרון רשמי לשאלה זו."}

    best = candidates[0]
    raw_source = result.get("source_file") or best.get("source_file")
    return {
        "found": True,
        "solution_text": solution_text,
        "source_file": _display_source(raw_source),
        "page": result.get("page") or best.get("page"),
        "topic": topic or best.get("topic"),
    }
