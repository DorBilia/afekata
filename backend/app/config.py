"""Central configuration. Loads .env with OVERRIDE on purpose.

This machine has a stale system-level OPENAI_API_KEY that shadows the project key;
without override the SDK would pick up the bad key and fail with 401. See AGENTS.md.
"""
from __future__ import annotations

import os
from pathlib import Path
from dotenv import load_dotenv

BACKEND_DIR = Path(__file__).resolve().parent.parent

# override=True is critical — do not change without reading AGENTS.md "gotchas".
load_dotenv(BACKEND_DIR / ".env", override=True)


def _resolve(p: str) -> Path:
    path = Path(p)
    return path if path.is_absolute() else (BACKEND_DIR / path).resolve()


class Settings:
    openai_api_key: str = os.environ.get("OPENAI_API_KEY", "")
    chat_model: str = os.environ.get("CHAT_MODEL", "gpt-4o-mini")
    embed_model: str = os.environ.get("EMBED_MODEL", "text-embedding-3-small")

    course_materials_dir: Path = _resolve(
        os.environ.get(
            "COURSE_MATERIALS_DIR",
            "../מבני נתונים הרצאה - מרוכז - 251011700-0-20251_20260528_1459",
        )
    )
    data_dir: Path = _resolve(os.environ.get("DATA_DIR", "./data"))

    cors_allow_origins: list[str] = [
        o.strip() for o in os.environ.get("CORS_ALLOW_ORIGINS", "*").split(",") if o.strip()
    ]

    # RAG params
    chunk_chars: int = int(os.environ.get("CHUNK_CHARS", "1100"))
    chunk_overlap: int = int(os.environ.get("CHUNK_OVERLAP", "200"))
    retrieve_top_k: int = int(os.environ.get("RETRIEVE_TOP_K", "6"))

    # Exam / practice question bank (separate from course materials)
    test_materials_dir: Path = _resolve(
        os.environ.get("TEST_MATERIALS_DIR", "./data/test_materials")
    )
    test_chunk_chars: int = int(os.environ.get("TEST_CHUNK_CHARS", "600"))
    test_chunk_overlap: int = int(os.environ.get("TEST_CHUNK_OVERLAP", "100"))
    test_retrieve_top_k: int = int(os.environ.get("TEST_RETRIEVE_TOP_K", "18"))

    @property
    def index_dir(self) -> Path:
        d = self.data_dir / "index"
        d.mkdir(parents=True, exist_ok=True)
        return d

    @property
    def test_index_dir(self) -> Path:
        d = self.data_dir / "index" / "tests"
        d.mkdir(parents=True, exist_ok=True)
        return d

    @property
    def solution_index_dir(self) -> Path:
        d = self.data_dir / "index" / "test_solutions"
        d.mkdir(parents=True, exist_ok=True)
        return d

    @property
    def test_solutions_dir(self) -> Path:
        return self.test_materials_dir / "_solutions"

    @property
    def db_path(self) -> Path:
        self.data_dir.mkdir(parents=True, exist_ok=True)
        return self.data_dir / "afekata.db"


settings = Settings()
