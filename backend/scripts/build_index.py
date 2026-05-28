"""Build/rebuild the RAG vector index from the course materials.

Usage:  python scripts/build_index.py
"""
import logging
import sys
from pathlib import Path

# allow running as a script: add backend/ to path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

# force UTF-8 stdout on Windows (cp1252 crashes on Hebrew)
try:
    sys.stdout.reconfigure(encoding="utf-8")
    sys.stderr.reconfigure(encoding="utf-8")
except Exception:
    pass

logging.basicConfig(level=logging.INFO, format="%(levelname)s %(name)s: %(message)s")

from app.rag.ingest import build_index  # noqa: E402

if __name__ == "__main__":
    result = build_index()
    print("\n=== INDEX BUILT ===")
    print(f"chunks: {result['chunks']}")
    print(f"topics ({len(result['topics'])}):")
    for t in result["topics"]:
        print(f"  - {t}")
