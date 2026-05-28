"""AfekaTA FastAPI app — REST backend for the BASE44 frontend.

Wires the multi-agent chat, lecturer rules/assignments, and the difficulty dashboard.
CORS is open so the (later) BASE44 frontend can call it directly.
"""
from __future__ import annotations

import logging
from pathlib import Path

from fastapi import APIRouter, FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse

from app.agents import retrieval_agent, solution_retrieval_agent, test_retrieval_agent
from app.api import chat, dashboard, lecturer, questions
from app.config import settings
from app.storage import db

logging.basicConfig(level=logging.INFO, format="%(levelname)s %(name)s: %(message)s")

app = FastAPI(
    title="AfekaTA API",
    version="0.1.0",
    description="Multi-agent RAG teaching assistant for Afeka's Data Structures course.",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_allow_origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


def _ensure_test_index() -> None:
    """Build the exam index on boot when materials exist but embeddings were never created."""
    from app.rag.test_ingest import build_test_index, has_indexable_files

    if not has_indexable_files():
        return
    if test_retrieval_agent.index_ready():
        return
    try:
        result = build_test_index()
        test_retrieval_agent.reload_store()
        solution_retrieval_agent.reload_store()
        logging.getLogger("afekata").info(
            "Auto-built test indexes: %s question chunks, %s solution chunks",
            result.get("chunks"),
            result.get("solution_chunks", 0),
        )
    except Exception as exc:
        logging.getLogger("afekata").warning(
            "Test index auto-build failed (run build_test_index.py): %s", exc
        )


@app.on_event("startup")
def _startup() -> None:
    db.init_db()
    _ensure_test_index()


# ---- system / admin ----
system = APIRouter(prefix="/api", tags=["system"])


@system.get("/health")
def health() -> dict:
    return {
        "status": "ok",
        "index_ready": retrieval_agent.index_ready(),
        "chunks": retrieval_agent._store().size,
        "test_index_ready": test_retrieval_agent.index_ready(),
        "test_chunks": test_retrieval_agent._store().size,
        "solution_index_ready": solution_retrieval_agent.index_ready(),
        "solution_chunks": solution_retrieval_agent._store().size,
        "chat_model": settings.chat_model,
        "embed_model": settings.embed_model,
    }


@system.get("/topics")
def topics() -> dict:
    return {"topics": retrieval_agent.topics()}


@system.post("/admin/reindex")
def reindex() -> dict:
    from app.rag.ingest import build_index

    result = build_index()
    retrieval_agent.reload_store()
    return {"status": "rebuilt", **result}


@system.post("/admin/reindex-tests")
def reindex_tests() -> dict:
    from app.rag.test_ingest import build_test_index, has_indexable_files

    if not has_indexable_files():
        from fastapi import HTTPException

        raise HTTPException(
            status_code=400,
            detail=(
                "לא נמצאו קבצי מבחן ב-test_materials. "
                "הוסיפו תמונות שאלה ב-<מבחן>/questions/*.png "
                "(או PDF בתת-תיקיית מבחן, לא ב-_solutions/)."
            ),
        )
    result = build_test_index()
    test_retrieval_agent.reload_store()
    solution_retrieval_agent.reload_store()
    return {
        "status": "rebuilt",
        "test_index_ready": True,
        "solution_index_ready": solution_retrieval_agent.index_ready(),
        **result,
    }


@system.get("/share/config")
def share_config() -> dict:
    """Lecturer feature #3 — config a BASE44 student widget/link can render from."""
    return {
        "name": "AfekaTA",
        "course": "מבני נתונים",
        "welcome": "שלום! אני AfekaTA, עוזר ההוראה של הקורס. שאלו אותי כל דבר על החומר.",
        "chat_endpoint": "/api/chat",
        "topics": retrieval_agent.topics(),
    }


app.include_router(system)
app.include_router(chat.router)
app.include_router(questions.router)
app.include_router(lecturer.router)
app.include_router(dashboard.router)

# ---- demo UI (dev preview; the production frontend will be BASE44) ----
_STATIC = Path(__file__).resolve().parent / "static"


@app.get("/", include_in_schema=False)
def home() -> FileResponse:
    return FileResponse(_STATIC / "index.html")
