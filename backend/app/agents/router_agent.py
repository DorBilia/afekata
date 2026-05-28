"""RouterAgent — first stage of the pipeline.

Classifies the student's message (intent), guesses the relevant course topic from the
known topic list, and rewrites the message into a self-contained search query (resolving
references to earlier turns). Output drives retrieval and policy decisions.
"""
from __future__ import annotations

from app.agents.base import chat_json

INTENTS = ["course_question", "assignment_help", "greeting", "off_topic"]

_SYSTEM = """אתה רכיב ניתוב (Router) במערכת עוזר הוראה לקורס "מבני נתונים".
תפקידך לנתח את הודעת הסטודנט ולהחזיר JSON בלבד.

עליך לקבוע:
- "intent": אחד מ-{course_question, assignment_help, greeting, off_topic}
  * course_question = שאלה על חומר הקורס (הגדרות, אלגוריתמים, סיבוכיות וכו').
  * assignment_help = הסטודנט מבקש עזרה בפתרון מטלה/שאלה ספציפית שניתנה לו.
  * greeting = ברכה/סמול־טוק/שאלה על המערכת עצמה.
  * off_topic = לא קשור לקורס מבני נתונים.
- "topic": שם הנושא הקרוב ביותר מתוך רשימת הנושאים שתינתן, או null אם לא ברור/לא רלוונטי.
- "needs_retrieval": true אם צריך לחפש בחומר הקורס כדי לענות, אחרת false.
- "standalone_query": ניסוח עצמאי ומלא של השאלה לחיפוש סמנטי, כולל פתרון התייחסויות
  להודעות קודמות (למשל "ומה הסיבוכיות שלו?" -> "מה הסיבוכיות של ...?"). בעברית.

החזר אך ורק JSON עם המפתחות: intent, topic, needs_retrieval, standalone_query.
"""


def run(message: str, history: list[dict], topics: list[str]) -> dict:
    hist_txt = "\n".join(f"{m['role']}: {m['content']}" for m in history[-6:]) or "(אין)"
    user = (
        f"רשימת הנושאים בקורס:\n{chr(10).join('- ' + t for t in topics)}\n\n"
        f"היסטוריית השיחה האחרונה:\n{hist_txt}\n\n"
        f'הודעת הסטודנט עכשיו:\n"{message}"'
    )
    out = chat_json(_SYSTEM, user, temperature=0.0, max_tokens=400)

    intent = out.get("intent")
    if intent not in INTENTS:
        intent = "course_question"
    topic = out.get("topic")
    if topic not in topics:
        topic = None
    # Content questions ALWAYS retrieve — never trust the model to skip RAG here
    # (it sometimes returns needs_retrieval=false for clear course questions).
    needs_retrieval = intent in {"course_question", "assignment_help"}
    return {
        "intent": intent,
        "topic": topic,
        "needs_retrieval": needs_retrieval,
        "standalone_query": (out.get("standalone_query") or message).strip(),
    }
