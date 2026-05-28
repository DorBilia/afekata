"""TestRetrievalAgent — semantic search over the exam-question vector index."""
from __future__ import annotations

from functools import lru_cache

from app.agents.base import embed
from app.config import settings
from app.rag.vector_store import VectorStore


@lru_cache(maxsize=1)
def _store() -> VectorStore:
    return VectorStore(settings.test_index_dir)


def reload_store() -> None:
    _store.cache_clear()


def index_ready() -> bool:
    return _store().size > 0


def topics() -> list[str]:
    return _store().topics()


def run(
    query: str,
    top_k: int | None = None,
    min_score: float = 0.22,
) -> list[dict]:
    qv = embed(query)
    hits = _store().search(
        qv, top_k=top_k or settings.test_retrieve_top_k, allowed_topics=None
    )
    return [h for h in hits if h.get("score", 0) >= min_score]


def format_candidates(chunks: list[dict]) -> str:
    blocks = []
    for i, ch in enumerate(chunks, start=1):
        kind = ch.get("kind", "test")
        if kind == "question_image":
            blocks.append(
                f"[מועמד {i}] (סוג: תמונת שאלה, קובץ: {ch['source_file']}, "
                f"מבחן: {ch['topic']}, ציון: {ch.get('score', 0):.2f})\n"
                f"מילות חיפוש: {ch['text']}"
            )
        else:
            blocks.append(
                f"[מועמד {i}] (קובץ: {ch['source_file']}, עמוד {ch['page']}, "
                f"מבחן: {ch['topic']}, ציון: {ch.get('score', 0):.2f})\n{ch['text']}"
            )
    return "\n\n".join(blocks)
