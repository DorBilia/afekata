"""SolutionRetrievalAgent — search official answer keys in _solutions/ index."""
from __future__ import annotations

from functools import lru_cache

from app.agents.base import embed
from app.config import settings
from app.rag.vector_store import VectorStore

_TOPIC_ALIASES: dict[str, list[str]] = {
    "2025א": ["2025א", "2025"],
    "2025": ["2025", "2025א"],
}


def _allowed_topics(topic: str | None) -> list[str] | None:
    if not topic:
        return None
    return _TOPIC_ALIASES.get(topic, [topic])


@lru_cache(maxsize=1)
def _store() -> VectorStore:
    return VectorStore(settings.solution_index_dir)


def reload_store() -> None:
    _store.cache_clear()


def index_ready() -> bool:
    return _store().size > 0


def run(
    query: str,
    topic: str | None = None,
    top_k: int | None = None,
    min_score: float = 0.2,
) -> list[dict]:
    qv = embed(query)
    allowed = _allowed_topics(topic)
    hits = _store().search(
        qv,
        top_k=top_k or settings.test_retrieve_top_k,
        allowed_topics=allowed,
    )
    return [h for h in hits if h.get("score", 0) >= min_score]


def format_candidates(chunks: list[dict]) -> str:
    blocks = []
    for i, ch in enumerate(chunks, start=1):
        blocks.append(
            f"[מקור פתרון {i}] (קובץ: {ch['source_file']}, עמוד {ch['page']}, "
            f"מבחן: {ch['topic']}, ציון: {ch.get('score', 0):.2f})\n{ch['text']}"
        )
    return "\n\n".join(blocks)
