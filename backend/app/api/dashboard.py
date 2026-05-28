"""Dashboard endpoints — lecturer feature #2 (difficulty insights) and
student feature #2 (personal difficulty tracking). Backend only; BASE44 renders the UI."""
from __future__ import annotations

from fastapi import APIRouter

from app.storage import db

router = APIRouter(prefix="/api/dashboard", tags=["dashboard"])


@router.get("/insights")
def insights() -> dict:
    """Aggregated view for the lecturer: where students struggle most."""
    return {
        "overview": db.overview_counts(),
        "by_topic": db.difficulty_by_topic(),
        "recent_hard_questions": db.recent_hard_questions(limit=20),
    }


@router.get("/student/{session_id}")
def student(session_id: str) -> dict:
    """Personal difficulty tracking for a single student session."""
    return db.student_progress(session_id)
