"""Index pre-made question images under <exam>/questions/ for image-based display."""
from __future__ import annotations

import logging
from pathlib import Path

from app.config import settings

logger = logging.getLogger("afekata.question_images")

IMAGE_EXTENSIONS = {".png", ".jpg", ".jpeg", ".webp", ".gif"}
QUESTIONS_DIR_NAME = "questions"


def _sidecar_text(img_path: Path) -> str:
    """Optional .txt with the same stem — used for search, hints, and solutions."""
    for ext in (".txt", ".md"):
        sidecar = img_path.with_suffix(ext)
        if sidecar.exists():
            return " ".join(sidecar.read_text(encoding="utf-8", errors="ignore").split())
    return ""


def _search_text(img_path: Path, topic: str) -> str:
    sidecar = _sidecar_text(img_path)
    stem = img_path.stem.replace("-", " ").replace("_", " ")
    base = f"מבחן {topic} שאלה {stem}"
    return f"{base}. {sidecar}".strip() if sidecar else base


def _iter_image_dirs(root: Path):
    """Yield (topic, questions_dir) for each exam folder or questions/<topic> layout."""
    if not root.exists():
        return
    # Layout A: test_materials/<topic>/questions/
    for child in sorted(root.iterdir()):
        if not child.is_dir() or child.name.startswith("_"):
            continue
        qdir = child / QUESTIONS_DIR_NAME
        if qdir.is_dir():
            yield child.name, qdir
    # Layout B: test_materials/questions/<topic>/
    shared = root / QUESTIONS_DIR_NAME
    if shared.is_dir():
        for child in sorted(shared.iterdir()):
            if child.is_dir() and not child.name.startswith("_"):
                yield child.name, child


def build_image_chunks(root: Path | None = None) -> list[dict]:
    root = root or settings.test_materials_dir
    chunks: list[dict] = []
    cid_offset = 0
    images_ok = 0
    for topic, qdir in _iter_image_dirs(root):
        for img in sorted(qdir.iterdir()):
            if not img.is_file() or img.suffix.lower() not in IMAGE_EXTENSIONS:
                continue
            rel = img.relative_to(root)
            sidecar = _sidecar_text(img)
            text = _search_text(img, topic)
            chunks.append(
                {
                    "id": cid_offset,
                    "kind": "question_image",
                    "topic": topic,
                    "source_file": img.name,
                    "source_path": str(rel).replace("\\", "/"),
                    "image_file": img.name,
                    "page": 0,
                    "chunk_index": 0,
                    "text": text,
                    "caption": sidecar,
                }
            )
            cid_offset += 1
            images_ok += 1
    logger.info("Question images: %d indexed", images_ok)
    return chunks


def has_question_images(root: Path | None = None) -> bool:
    root = root or settings.test_materials_dir
    for _, qdir in _iter_image_dirs(root):
        for img in qdir.iterdir():
            if img.is_file() and img.suffix.lower() in IMAGE_EXTENSIONS:
                return True
    return False


def resolve_image_path(topic: str, filename: str) -> Path | None:
    """Safe path resolution for serving a question image."""
    root = settings.test_materials_dir.resolve()
    if ".." in filename or "/" in filename or "\\" in filename:
        return None
    candidates = [
        root / topic / QUESTIONS_DIR_NAME / filename,
        root / QUESTIONS_DIR_NAME / topic / filename,
    ]
    for path in candidates:
        try:
            resolved = path.resolve()
            if resolved.is_file() and resolved.is_relative_to(root):
                return resolved
        except (ValueError, OSError):
            continue
    return None
