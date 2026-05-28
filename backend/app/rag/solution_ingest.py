"""Build vector index from official answer keys under test_materials/_solutions/."""
from __future__ import annotations

import logging
from pathlib import Path

from openai import OpenAI

from app.config import settings
from app.rag import extractors
from app.rag.ingest import chunk_text, embed_texts
from app.rag.test_ingest import _clean
from app.rag.vector_store import VectorStore

logger = logging.getLogger("afekata.solution_ingest")


def _solutions_root() -> Path:
    return settings.test_materials_dir / "_solutions"


def _iter_files(root: Path):
    if not root.exists():
        return
    for path in sorted(root.rglob("*")):
        if not path.is_file():
            continue
        if path.suffix.lower() not in (
            extractors.SUPPORTED | extractors.KNOWN_UNSUPPORTED
        ):
            continue
        yield path


def _topic_of(path: Path, root: Path) -> str:
    rel = path.relative_to(root)
    if len(rel.parts) > 1:
        return rel.parts[0]
    return path.stem or "כללי"


def has_solution_files() -> bool:
    return any(True for _ in _iter_files(_solutions_root()))


def build_chunks() -> list[dict]:
    root = _solutions_root()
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
                chunk_text(
                    pg["text"],
                    settings.test_chunk_chars,
                    settings.test_chunk_overlap,
                )
            ):
                chunks.append(
                    {
                        "id": cid,
                        "kind": "solution",
                        "topic": topic,
                        "source_file": path.name,
                        "source_path": str(path.relative_to(root)),
                        "page": pg["page"],
                        "chunk_index": ci,
                        "text": _clean(piece),
                    }
                )
                cid += 1
    logger.info(
        "Solution index: %d chunks from %d files (%d skipped)",
        len(chunks),
        files_ok,
        files_skipped,
    )
    return chunks


def build_solution_index() -> dict:
    root = _solutions_root()
    root.mkdir(parents=True, exist_ok=True)
    chunks = build_chunks()
    if not chunks:
        idx_dir = settings.solution_index_dir
        idx_dir.mkdir(parents=True, exist_ok=True)
        (idx_dir / "meta.json").write_text("[]", encoding="utf-8")
        emb_path = idx_dir / "embeddings.npy"
        if emb_path.exists():
            emb_path.unlink()
        logger.info("No solution files — cleared solution index")
        return {"chunks": 0, "topics": []}

    client = OpenAI(api_key=settings.openai_api_key)
    embeddings = embed_texts(client, [c["text"] for c in chunks])
    store = VectorStore(settings.solution_index_dir)
    store.replace(embeddings, chunks)
    topics = store.topics()
    return {"chunks": store.size, "topics": topics}
