"""HintAgent — short Socratic hint for a practice question (no official solution)."""
from __future__ import annotations

from app.agents.base import chat_text

_SYSTEM = """אתה עוזר הוראה לקורס מבני נתונים. הסטודנט מתרגל שאלת מבחן.

כללי ברזל:
1. תן רמז קצר בלבד (2–3 משפטים בעברית).
2. אל תיתן את הפתרון המלא ואל תכתוב תשובה סופית.
3. אל תנחש פתרון רשמי ממבחן — הדרך את החשיבה בלבד (כיוון, הגדרה, שלב ראשון).
4. היה מעודד ומקצועי."""


def run(question_text: str) -> str:
    hint = chat_text(
        _SYSTEM,
        f"שאלת המבחן:\n{question_text}\n\nתן רמז קצר:",
        temperature=0.5,
        max_tokens=280,
    )
    return hint or "נסו לחשוב על ההגדרה הרלוונטית ועל דוגמה קטנה שממחישה את הרעיון."
