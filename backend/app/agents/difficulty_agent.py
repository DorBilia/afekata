"""DifficultyAgent — turns each exchange into a difficulty signal.

Estimates how much the student is struggling (1=trivial .. 5=very hard / confused) and
pins the topic + a finer subtopic. These events feed the lecturer dashboard (which topics
are hardest) and each student's personal progress tracking.
"""
from __future__ import annotations

from app.agents.base import chat_json

_SYSTEM = """אתה רכיב ניתוח קושי במערכת עוזר הוראה לקורס "מבני נתונים".
בהינתן שאלת סטודנט והתשובה שניתנה, העריך את רמת הקושי/הבלבול של הסטודנט והחזר JSON בלבד.

מפתחות:
- "topic": שם הנושא הכללי (מתוך הרשימה שתינתן אם מתאים, אחרת הנושא הקרוב).
- "subtopic": תת-נושא ספציפי (מחרוזת קצרה, למשל "פתרון התנגשויות בשרשור").
- "difficulty": מספר שלם 1-5. 1=שאלה טריוויאלית/ידע בסיסי, 3=שאלה רגילה,
  5=הסטודנט מתקשה מאוד / מבולבל / שואל שוב ושוב על אותו דבר.
- "rationale": משפט קצר בעברית המסביר את הציון.

החזר JSON בלבד עם המפתחות: topic, subtopic, difficulty, rationale.
"""


def run(message: str, answer: str, topic_hint: str | None, topics: list[str]) -> dict:
    user = (
        f"רשימת נושאי הקורס:\n{', '.join(topics)}\n\n"
        f"נושא משוער: {topic_hint or 'לא ידוע'}\n\n"
        f'שאלת הסטודנט: "{message}"\n\n'
        f'תקציר התשובה שניתנה: "{answer[:600]}"'
    )
    out = chat_json(_SYSTEM, user, temperature=0.0, max_tokens=250)

    try:
        diff = int(out.get("difficulty", 3))
    except (TypeError, ValueError):
        diff = 3
    diff = max(1, min(5, diff))

    topic = out.get("topic") or topic_hint
    if topics and topic not in topics:
        topic = topic_hint  # keep router's grounded guess if model invented one
    return {
        "topic": topic,
        "subtopic": (out.get("subtopic") or "").strip() or None,
        "difficulty": diff,
        "rationale": (out.get("rationale") or "").strip(),
    }
