"""Build the vector index from exam/test materials in TEST_MATERIALS_DIR.

Skips paths under `_solutions/` so official answer keys are never embedded.
"""
from __future__ import annotations

import logging
from pathlib import Path

from openai import OpenAI

from app.config import settings
from app.rag import extractors
from app.rag.ingest import _clean, chunk_text, embed_texts
from app.rag.vector_store import VectorStore

logger = logging.getLogger("afekata.test_ingest")

# Folders/files never indexed as exam questions
_SKIP_PARTS = {"sample-exam", "sample_test"}
QUESTIONS_DIR_NAME = "questions"


def _should_skip(path: Path, root: Path) -> bool:
    rel = path.relative_to(root)
    if any(part.startswith("_") for part in rel.parts):
        return True
    if rel.parts and rel.parts[0] in _SKIP_PARTS:
        return True
    return False


def _iter_files(root: Path):
    for path in sorted(root.rglob("*")):
        if not path.is_file():
            continue
        if QUESTIONS_DIR_NAME in path.parts:
            continue
        if path.suffix.lower() not in (
            extractors.SUPPORTED | extractors.KNOWN_UNSUPPORTED
        ):
            continue
        if _should_skip(path, root):
            continue
        yield path


def _topic_of(path: Path, root: Path) -> str:
    """Subfolder name, or file stem when the exam sits directly under test_materials/."""
    rel = path.relative_to(root)
    if len(rel.parts) > 1:
        return rel.parts[0]
    return path.stem or "כללי"


def has_indexable_files(root: Path | None = None) -> bool:
    from app.rag.question_image_ingest import has_question_images

    root = root or settings.test_materials_dir
    if not root.exists():
        return False
    if has_question_images(root):
        return True
    return any(True for _ in _iter_files(root))


def build_chunks(root: Path) -> list[dict]:
    from app.rag.question_image_ingest import build_image_chunks, has_question_images

    if has_question_images(root):
        image_chunks = build_image_chunks(root)
        for i, ch in enumerate(image_chunks):
            ch["id"] = i
        logger.info(
            "Test index: images-only mode (%d question-image entries)",
            len(image_chunks),
        )
        return image_chunks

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
                        "kind": "test",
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
        "Test index: %d text chunks from %d files (%d skipped)",
        len(chunks),
        files_ok,
        files_skipped,
    )

    from app.rag.question_image_ingest import build_image_chunks

    image_chunks = build_image_chunks(root)
    for i, ch in enumerate(image_chunks):
        ch["id"] = len(chunks) + i
    chunks.extend(image_chunks)
    if image_chunks:
        logger.info("Test index: added %d question-image entries", len(image_chunks))

    return chunks


def build_test_index(*, include_solutions: bool = True) -> dict:
    root = settings.test_materials_dir
    root.mkdir(parents=True, exist_ok=True)
    if not root.exists():
        raise FileNotFoundError(f"Test materials dir not found: {root}")

    chunks = build_chunks(root)
    if not chunks:
        raise RuntimeError(
            f"No indexable content in {root}. Add "
            f"<exam>/questions/*.png (+ optional .txt sidecars) and/or exam PDFs."
        )

    client = OpenAI(api_key=settings.openai_api_key)
    embeddings = embed_texts(client, [c["text"] for c in chunks])

    store = VectorStore(settings.test_index_dir)
    store.replace(embeddings, chunks)

    topics = store.topics()
    logger.info("Test index built: %d chunks across %d topics", store.size, len(topics))
    out: dict = {"chunks": store.size, "topics": topics}

    if include_solutions:
        from app.rag.solution_ingest import build_solution_index

        sol = build_solution_index()
        out["solution_chunks"] = sol["chunks"]
        out["solution_topics"] = sol["topics"]

    return out
