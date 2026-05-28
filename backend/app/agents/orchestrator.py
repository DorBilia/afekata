"""Orchestrator — coordinates the multi-agent pipeline for one student turn.

    Router → Policy → Retrieval → Tutor → Difficulty

Assembles the final answer + exact references, and persists the transcript and the
difficulty signal. This is the single entry point the API calls.
"""
from __future__ import annotations

import logging

from app.agents import (
    difficulty_agent,
    policy_agent,
    retrieval_agent,
    router_agent,
    tutor_agent,
)
from app.storage import db

logger = logging.getLogger("afekata.orchestrator")

_GREETING = (
    "שלום! אני AfekaTA, עוזר ההוראה של קורס מבני נתונים. "
    "אפשר לשאול אותי על כל נושא שנלמד — מחסניות, עצים, סיבוכיות, טבלאות גיבוב ועוד. "
    "כל תשובה שאתן תכלול הפניות מדויקות לחומר הקורס. במה אפשר לעזור?"
)
_OFF_TOPIC = (
    "אני כאן כדי לעזור בחומר של קורס מבני נתונים. "
    "אפשר לשאול אותי על אלגוריתמים, מבני נתונים, סיבוכיות וכו'. מה תרצה לדעת?"
)


def _build_references(chunks: list[dict], used: list[int]) -> list[dict]:
    """Map the tutor's cited source indices back to file/page metadata, de-duplicated."""
    refs, seen = [], set()
    for n in used:
        if 1 <= n <= len(chunks):
            ch = chunks[n - 1]
            key = (ch["source_file"], ch["page"])
            if key in seen:
                continue
            seen.add(key)
            refs.append(
                {
                    "n": n,
                    "source_file": ch["source_file"],
                    "page": ch["page"],
                    "topic": ch["topic"],
                    "score": round(ch.get("score", 0.0), 3),
                }
            )
    return refs


def handle(session_id: str, message: str) -> dict:
    policy = db.get_policy()
    history = db.get_history(session_id)
    topics = retrieval_agent.topics()

    # 1) Route
    router = router_agent.run(message, history, topics)
    intent = router["intent"]

    db.log_message(session_id, "user", message, topic=router["topic"])

    # Short-circuit non-content intents (no retrieval / no difficulty logging)
    if intent in {"greeting", "off_topic"}:
        answer = _GREETING if intent == "greeting" else _OFF_TOPIC
        db.log_message(session_id, "assistant", answer, topic=None, refs=[])
        return {
            "answer": answer, "references": [], "intent": intent,
            "topic": None, "difficulty": None, "out_of_scope": False,
        }

    # 2) Policy (guardrails + scope)
    pol = policy_agent.apply(policy, router)

    # 3) Retrieve — embed once; get in-scope chunks + grounded topic + unfiltered hits
    chunks, grounded_topic, all_hits = retrieval_agent.retrieve_with_topic(
        router["standalone_query"], pol["scope_topics"]
    )
    grounded_topic = grounded_topic or router["topic"]

    # out-of-scope is judged from the retrieved hits + scores, not the router's guess
    out_of_scope, scope_note = policy_agent.out_of_scope_check(
        pol["allowed_topics"], all_hits
    )
    instructions = pol["instructions"] + ("\n" + scope_note if scope_note else "")
    if out_of_scope:
        chunks = []  # don't answer out-of-scope material; tutor will redirect

    context = retrieval_agent.format_context(chunks)

    # 4) Tutor (grounded answer + references)
    tutor = tutor_agent.run(
        message, history, context,
        answer_mode=pol["answer_mode"],
        policy_instructions=instructions,
        intent=intent,
    )
    references = _build_references(chunks, tutor["used_sources"])

    # 5) Difficulty signal (dashboard + student tracking)
    diff = difficulty_agent.run(message, tutor["answer"], grounded_topic, topics)
    db.log_difficulty(
        session_id, diff["topic"], diff["subtopic"], diff["difficulty"], message
    )

    db.log_message(
        session_id, "assistant", tutor["answer"],
        topic=diff["topic"], refs=references,
    )

    return {
        "answer": tutor["answer"],
        "references": references,
        "intent": intent,
        "topic": diff["topic"],
        "difficulty": diff["difficulty"],
        "out_of_scope": out_of_scope,
    }
