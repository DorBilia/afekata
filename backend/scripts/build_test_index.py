"""Build/rebuild the exam-question vector index from TEST_MATERIALS_DIR.

Usage:  python scripts/build_test_index.py
"""
import logging
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

try:
    sys.stdout.reconfigure(encoding="utf-8")
    sys.stderr.reconfigure(encoding="utf-8")
except Exception:
    pass

logging.basicConfig(level=logging.INFO, format="%(levelname)s %(name)s: %(message)s")

from app.rag.test_ingest import build_test_index  # noqa: E402

if __name__ == "__main__":
    result = build_test_index()
    print("\n=== TEST INDEX BUILT ===")
    print(f"chunks: {result['chunks']}")
    print(f"topics ({len(result['topics'])}):")
    for t in result["topics"]:
        print(f"  - {t}")
