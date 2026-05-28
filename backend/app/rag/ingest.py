"""Build the RAG index from the hard-coded course materials.

Walks COURSE_MATERIALS_DIR, extracts text per page/slide, chunks with overlap, attaches
metadata (topic = subfolder name, source file, page), embeds via OpenAI, and writes the
vector store. Topic-per-folder powers both scope filtering and the difficulty dashboard.
"""
from __future__ import annotations

import logging
from pathlib import Path

import numpy as np
from openai import OpenAI

from app.config import settings
from app.rag import extractors
from app.rag.vector_store import VectorStore

logger = logging.getLogger("afekata.ingest")

_EMBED_BATCH = 96


def _clean(text: str) -> str:
    # collapse whitespace; keep Hebrew/Latin as-is
    return " ".join(text.split())


def chunk_text(text: str, size: int, overlap: int) -> list[str]:
    text = _clean(text)
    if not text:
        return []
    if len(text) <= size:
        return [text]
    chunks: list[str] = []
    step = max(1, size - overlap)
    for start in range(0, len(text), step):
        piece = text[start : start + size]
        if piece.strip():
            chunks.append(piece)
        if start + size >= len(text):
            break
    return chunks


def _iter_files(root: Path):
    for path in sorted(root.rglob("*")):
        if path.is_file() and path.suffix.lower() in (
            extractors.SUPPORTED | extractors.KNOWN_UNSUPPORTED
        ):
            yield path


def _topic_of(path: Path, root: Path) -> str:
    """Top-level subfolder under the materials root = the course topic."""
    rel = path.relative_to(root)
    return rel.parts[0] if len(rel.parts) > 1 else "כללי"


def build_chunks(root: Path) -> list[dict]:
    chunks: list[dict] = []
    cid = 0
    files_ok, files_skipped = 0, 0
    for path in _iter_files(root):
        pages = extractors.extract(path)
        if not pages:
            files_skipped += 1
            continue
        files_ok += 1
        topic = _topic_of(path, root)
        for pg in pages:
            for ci, piece in enumerate(
                chunk_text(pg["text"], settings.chunk_chars, settings.chunk_overlap)
            ):
                chunks.append(
                    {
                        "id": cid,
                        "topic": topic,
                        "source_file": path.name,
                        "source_path": str(path.relative_to(root)),
                        "page": pg["page"],
                        "chunk_index": ci,
                        "text": piece,
                    }
                )
                cid += 1
    logger.info(
        "Extracted %d chunks from %d files (%d skipped)",
        len(chunks),
        files_ok,
        files_skipped,
    )
    return chunks


def embed_texts(client: OpenAI, texts: list[str]) -> np.ndarray:
    vecs: list[list[float]] = []
    for i in range(0, len(texts), _EMBED_BATCH):
        batch = texts[i : i + _EMBED_BATCH]
        resp = client.embeddings.create(model=settings.embed_model, input=batch)
        vecs.extend(d.embedding for d in resp.data)
        logger.info("Embedded %d/%d", min(i + _EMBED_BATCH, len(texts)), len(texts))
    return np.array(vecs, dtype=np.float32)


def build_index() -> dict:
    root = settings.course_materials_dir
    if not root.exists():
        raise FileNotFoundError(f"Course materials dir not found: {root}")

    chunks = build_chunks(root)
    if not chunks:
        raise RuntimeError("No extractable content found in course materials.")

    client = OpenAI(api_key=settings.openai_api_key)
    embeddings = embed_texts(client, [c["text"] for c in chunks])

    store = VectorStore(settings.index_dir)
    store.replace(embeddings, chunks)

    topics = store.topics()
    logger.info("Index built: %d chunks across %d topics", store.size, len(topics))
    return {"chunks": store.size, "topics": topics}
