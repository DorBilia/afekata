"""TutorAgent — produces the grounded Hebrew answer with precise references.

Answers ONLY from the retrieved sources, citing them inline as 【מקור N】, and returns the
list of source indices it actually used so the orchestrator can build an exact reference
list (file + page). Honors the answer mode set by the PolicyAgent (full vs guidance-only).
"""
from __future__ import annotations

from app.agents.base import chat_json

_SYSTEM = """אתה "AfekaTA" — עוזר הוראה (TA) לקורס "מבני נתונים" במכללת אפקה.
אתה מדבר עברית, בגובה העיניים, בסבלנות ובדיוק מקצועי.

כללי ברזל:
1. ענה אך ורק על סמך "המקורות" שסופקו לך מחומר הקורס. אל תמציא מידע שאינו במקורות.
2. כל טענה מקצועית בתשובה חייבת להפנות למקור באמצעות הסימון 【מקור N】 (N = מספר המקור).
3. אם המקורות אינם מספיקים כדי לענות, אמור זאת בכנות והצע לסטודנט לחדד את השאלה — אל תנחש.
4. הקפד על דיוק מתמטי (סיבוכיות, הוכחות, אלגוריתמים). השתמש בדוגמאות קצרות כשזה עוזר.
5. כבד את ההנחיות והחוקים של המרצה שיינתנו לך.

החזר JSON בלבד במבנה:
{"answer": "<התשובה בעברית עם סימוני 【מקור N】>", "used_sources": [<מספרי המקורות שבהם השתמשת>]}
"""


def run(
    message: str,
    history: list[dict],
    context: str,
    *,
    answer_mode: str,
    policy_instructions: str,
    intent: str,
) -> dict:
    hist_txt = "\n".join(f"{m['role']}: {m['content']}" for m in history[-6:]) or "(אין)"

    mode_note = (
        "מצב מענה: הדרכה בלבד — אל תיתן את התשובה/הפתרון הסופי, הדרך את הסטודנט אליו."
        if answer_mode == "guidance"
        else "מצב מענה: תשובה מלאה ומפורטת."
    )

    user = (
        f"חוקי המרצה:\n{policy_instructions}\n\n"
        f"{mode_note}\n\n"
        f"היסטוריית השיחה:\n{hist_txt}\n\n"
        f"המקורות מחומר הקורס:\n{context or '(לא נמצאו מקורות רלוונטיים)'}\n\n"
        f'שאלת הסטודנט:\n"{message}"\n\n'
        "ענה לפי הכללים והחזר JSON בלבד."
    )

    out = chat_json(_SYSTEM, user, temperature=0.3, max_tokens=1600)
    answer = (out.get("answer") or "").strip()
    used = out.get("used_sources") or []
    used = [int(i) for i in used if isinstance(i, (int, float, str)) and str(i).isdigit()]
    if not answer:
        answer = "מצטער, לא הצלחתי לנסח תשובה כרגע. אפשר לנסות לנסח את השאלה מחדש?"
    return {"answer": answer, "used_sources": used}
