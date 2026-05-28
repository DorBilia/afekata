"""PolicyAgent — enforces the lecturer's ruleset (guardrails).

Deterministic on purpose: guardrails should be predictable, not left to model whim.
Turns the stored policy + router result into:
  - retrieval scope (which topics may be searched),
  - answer_mode ("full" vs "guidance" — no final assignment answers),
  - a Hebrew instruction block injected into the tutor's prompt.

out_of_scope is decided separately (see `out_of_scope_check`) using the *grounded* topic
from retrieval, which is far more reliable than the router's pre-retrieval guess.
"""
from __future__ import annotations

_SOURCE_LABEL = {
    "material": "חומרי הקורס (מצגות ההרצאה)",
    "book": "ספר הקורס",
    "recording": "הקלטות ההרצאות",
}


def apply(policy: dict, router: dict) -> dict:
    allowed = policy.get("allowed_topics") or []   # [] => all topics
    scope_topics = allowed or None                 # None => no restriction
    intent = router.get("intent")

    # answer mode: block final assignment answers unless the lecturer permits it
    answer_mode = "full"
    if intent == "assignment_help" and not policy.get("allow_final_answers", False):
        answer_mode = "guidance"

    lines = []
    if allowed:
        lines.append(
            "היקף החומר שנלמד עד כה (ענה רק על נושאים אלה): " + ", ".join(allowed) + "."
        )
    else:
        lines.append("כל נושאי הקורס בהיקף הלימוד.")

    src = _SOURCE_LABEL.get(policy.get("source_preference", "material"), "חומרי הקורס")
    lines.append(f"בסס את התשובות על {src}.")

    if answer_mode == "guidance":
        lines.append(
            "הסטודנט מבקש עזרה במטלה. אסור לתת את הפתרון הסופי או את התשובה הסופית. "
            "הדרך אותו עם רמזים, שאלות מנחות, הסבר השיטה והעקרונות — אך הוא חייב להגיע "
            "לתשובה הסופית בעצמו."
        )
    custom = (policy.get("custom_instructions") or "").strip()
    if custom:
        lines.append("הנחיות נוספות מהמרצה: " + custom)

    return {
        "scope_topics": scope_topics,
        "answer_mode": answer_mode,
        "allowed_topics": allowed,
        "instructions": "\n".join(f"- {l}" for l in lines),
    }


_SCOPE_MARGIN = 0.03


def out_of_scope_check(allowed_topics: list[str], hits: list[dict]) -> tuple[bool, str]:
    """Out of scope when the single best-matching chunk belongs to a topic outside the
    lecturer's taught scope AND clearly out-scores the best in-scope chunk.

    Using the top hit (what the question is really about) plus a score margin handles both
    cases cleanly: questions spanning two in-scope topics stay in scope (their best match
    is in-scope), while an excluded subtopic of an included topic (e.g. red-black trees
    under "trees") is caught because its best match dominates."""
    if not allowed_topics or not hits:
        return False, ""
    top = hits[0]
    if top["topic"] in allowed_topics:
        return False, ""
    in_scope = [h for h in hits if h["topic"] in allowed_topics]
    best_in = in_scope[0]["score"] if in_scope else 0.0
    if top.get("score", 0) - best_in >= _SCOPE_MARGIN:
        note = (
            "- שים לב: הנושא הזה מעבר לחומר שנלמד עד כה. הסבר זאת לסטודנט בעדינות, "
            "ואל תענה על השאלה לגופה — הצע להתמקד בנושאים שכבר נלמדו."
        )
        return True, note
    return False, ""
