"""RetrievalAgent — the RAG step.

Embeds the (standalone) query and pulls the most relevant course-material chunks from the
vector store, optionally restricted to the lecturer's in-scope topics. Returns chunks
carrying full citation metadata (file + page + topic) so answers can reference exact sources.
"""
from __future__ import annotations

from functools import lru_cache

from app.agents.base import embed
from app.config import settings
from app.rag.vector_store import VectorStore


@lru_cache(maxsize=1)
def _store() -> VectorStore:
    return VectorStore(settings.index_dir)


def reload_store() -> None:
    _store.cache_clear()


def index_ready() -> bool:
    return _store().size > 0


def topics() -> list[str]:
    return _store().topics()


def run(
    query: str,
    scope_topics: list[str] | None = None,
    top_k: int | None = None,
    min_score: float = 0.25,
) -> list[dict]:
    qv = embed(query)
    hits = _store().search(
        qv, top_k=top_k or settings.retrieve_top_k, allowed_topics=scope_topics
    )
    return [h for h in hits if h.get("score", 0) >= min_score]


def _grounded_topic(hits: list[dict]) -> str | None:
    """Most relevant topic among the top hits — a far more reliable signal than the
    router's guess, because it's grounded in what actually matched."""
    from collections import Counter

    top = hits[:3]
    if not top:
        return None
    counts = Counter(h["topic"] for h in top)
    best = counts.most_common(1)[0]
    # tie or all-distinct -> trust the single highest-scoring hit's topic
    return best[0] if best[1] > 1 else top[0]["topic"]


def retrieve_with_topic(
    query: str,
    scope_topics: list[str] | None = None,
    top_k: int | None = None,
    min_score: float = 0.25,
) -> tuple[list[dict], str | None, list[dict]]:
    """Embed once; return (chunks-for-answer, grounded_topic, unfiltered_hits).

    grounded_topic + unfiltered_hits come from an UNFILTERED search (the true best matches,
    with scores), so the orchestrator can detect out-of-scope questions reliably.
    chunks-for-answer are restricted to scope_topics.
    """
    k = top_k or settings.retrieve_top_k
    qv = embed(query)

    all_hits = [h for h in _store().search(qv, top_k=k, allowed_topics=None)
                if h.get("score", 0) >= min_score]
    grounded_topic = _grounded_topic(all_hits)

    if scope_topics:
        scoped = [h for h in all_hits if h["topic"] in scope_topics]
        if not scoped:  # nothing in scope among top-k — search within scope directly
            scoped = [h for h in _store().search(qv, top_k=k, allowed_topics=scope_topics)
                      if h.get("score", 0) >= min_score]
    else:
        scoped = all_hits
    return scoped, grounded_topic, all_hits


def format_context(chunks: list[dict]) -> str:
    """Number the chunks so the tutor can cite them by index."""
    blocks = []
    for i, ch in enumerate(chunks, start=1):
        blocks.append(
            f"[מקור {i}] (קובץ: {ch['source_file']}, עמוד {ch['page']}, נושא: {ch['topic']})\n"
            f"{ch['text']}"
        )
    return "\n\n".join(blocks)
