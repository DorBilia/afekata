"""Extract text from course material files, preserving page/slide numbers.

Returns a list of pages: [{"page": int, "text": str}, ...]. Page numbers are 1-based
so they can be cited directly to students ("slide 12", "page 7").

Supported: .pdf, .pptx, .docx, .txt, .md.
Unsupported (logged, skipped): legacy binary .ppt/.pps/.doc — python-pptx/python-docx
only read the modern OOXML formats.
"""
from __future__ import annotations

import logging
from pathlib import Path

logger = logging.getLogger("afekata.extractors")

SUPPORTED = {".pdf", ".pptx", ".docx", ".txt", ".md"}
KNOWN_UNSUPPORTED = {".ppt", ".pps", ".doc", ".ppsx"}


def _from_pdf(path: Path) -> list[dict]:
    from pypdf import PdfReader

    pages: list[dict] = []
    reader = PdfReader(str(path))
    for i, page in enumerate(reader.pages, start=1):
        try:
            text = page.extract_text() or ""
        except Exception as e:  # corrupt page — keep going
            logger.warning("PDF page %d of %s failed: %s", i, path.name, e)
            text = ""
        if text.strip():
            pages.append({"page": i, "text": text})
    return pages


def _from_pptx(path: Path) -> list[dict]:
    from pptx import Presentation

    pages: list[dict] = []
    prs = Presentation(str(path))
    for i, slide in enumerate(prs.slides, start=1):
        parts: list[str] = []
        for shape in slide.shapes:
            if shape.has_text_frame:
                for para in shape.text_frame.paragraphs:
                    line = "".join(run.text for run in para.runs).strip()
                    if line:
                        parts.append(line)
            if shape.has_table:
                for row in shape.table.rows:
                    cells = [c.text.strip() for c in row.cells if c.text.strip()]
                    if cells:
                        parts.append(" | ".join(cells))
        text = "\n".join(parts)
        if text.strip():
            pages.append({"page": i, "text": text})
    return pages


def _from_docx(path: Path) -> list[dict]:
    from docx import Document

    doc = Document(str(path))
    parts = [p.text.strip() for p in doc.paragraphs if p.text.strip()]
    for table in doc.tables:
        for row in table.rows:
            cells = [c.text.strip() for c in row.cells if c.text.strip()]
            if cells:
                parts.append(" | ".join(cells))
    text = "\n".join(parts)
    return [{"page": 1, "text": text}] if text.strip() else []


def _from_plain(path: Path) -> list[dict]:
    text = path.read_text(encoding="utf-8", errors="ignore")
    return [{"page": 1, "text": text}] if text.strip() else []


def extract(path: Path) -> list[dict]:
    """Extract pages from a single file. Returns [] for unsupported/empty files."""
    ext = path.suffix.lower()
    try:
        if ext == ".pdf":
            return _from_pdf(path)
        if ext == ".pptx":
            return _from_pptx(path)
        if ext == ".docx":
            return _from_docx(path)
        if ext in {".txt", ".md"}:
            return _from_plain(path)
    except Exception as e:
        logger.warning("Failed to extract %s: %s", path.name, e)
        return []

    if ext in KNOWN_UNSUPPORTED:
        logger.info("Skipping legacy format (not extractable): %s", path.name)
    else:
        logger.info("Skipping unknown file type: %s", path.name)
    return []
