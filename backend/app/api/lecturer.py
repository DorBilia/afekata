"""Lecturer endpoints — feature #1 (upload assignments + define rules/guidance)."""
from __future__ import annotations

import tempfile
from pathlib import Path

from fastapi import APIRouter, File, Form, HTTPException, UploadFile

from app.agents import retrieval_agent
from app.api.schemas import PolicyPatch
from app.rag import extractors
from app.storage import db

router = APIRouter(prefix="/api/lecturer", tags=["lecturer"])


# ---- rules / policy ----
@router.get("/policy")
def get_policy() -> dict:
    return db.get_policy()


@router.put("/policy")
def update_policy(patch: PolicyPatch) -> dict:
    if patch.allowed_topics is not None:
        known = set(retrieval_agent.topics())
        unknown = [t for t in patch.allowed_topics if t not in known]
        if unknown:
            raise HTTPException(400, detail=f"נושאים לא מוכרים: {unknown}")
    if patch.source_preference is not None and patch.source_preference not in {
        "material", "book", "recording",
    }:
        raise HTTPException(400, detail="source_preference חייב להיות material/book/recording")
    return db.update_policy(patch.model_dump(exclude_none=True))


# ---- topics (for the scope-selection UI) ----
@router.get("/topics")
def topics() -> dict:
    return {"topics": retrieval_agent.topics()}


# ---- assignments ----
@router.get("/assignments")
def list_assignments() -> list[dict]:
    return db.list_assignments()


@router.post("/assignments")
async def upload_assignment(
    title: str = Form(...),
    content: str | None = Form(None),
    file: UploadFile | None = File(None),
) -> dict:
    """Upload an assignment as raw text (content) OR as a file (PDF/DOCX/PPTX) to extract."""
    text = (content or "").strip()
    filename = None
    if file is not None:
        filename = file.filename
        suffix = Path(filename or "").suffix.lower()
        if suffix not in extractors.SUPPORTED:
            raise HTTPException(400, detail=f"סוג קובץ לא נתמך: {suffix}")
        data = await file.read()
        with tempfile.NamedTemporaryFile(delete=False, suffix=suffix) as tmp:
            tmp.write(data)
            tmp_path = Path(tmp.name)
        try:
            pages = extractors.extract(tmp_path)
        finally:
            tmp_path.unlink(missing_ok=True)
        text = "\n".join(p["text"] for p in pages).strip()

    if not text:
        raise HTTPException(400, detail="לא סופק תוכן (content) או קובץ עם טקסט נתמך.")
    return db.add_assignment(title=title, content=text, filename=filename)


@router.get("/assignments/{aid}")
def get_assignment(aid: int) -> dict:
    a = db.get_assignment(aid)
    if not a:
        raise HTTPException(404, detail="מטלה לא נמצאה")
    return a


@router.delete("/assignments/{aid}")
def delete_assignment(aid: int) -> dict:
    if not db.delete_assignment(aid):
        raise HTTPException(404, detail="מטלה לא נמצאה")
    return {"deleted": aid}
