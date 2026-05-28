"""Lightweight persisted vector store: numpy cosine similarity.

For a POC with a few thousand chunks, brute-force cosine over a normalized matrix is
instant and dependency-free (no Chroma/FAISS install pain on Windows). Embeddings are
L2-normalized at write time so similarity = dot product.
"""
from __future__ import annotations

import json
from pathlib import Path

import numpy as np


class VectorStore:
    def __init__(self, index_dir: Path):
        self.index_dir = Path(index_dir)
        self.index_dir.mkdir(parents=True, exist_ok=True)
        self._emb_path = self.index_dir / "embeddings.npy"
        self._meta_path = self.index_dir / "meta.json"
        self._emb: np.ndarray | None = None
        self._meta: list[dict] = []
        self.load()

    # ---- persistence ----------------------------------------------------
    def load(self) -> None:
        if self._emb_path.exists() and self._meta_path.exists():
            self._emb = np.load(self._emb_path)
            self._meta = json.loads(self._meta_path.read_text(encoding="utf-8"))
        else:
            self._emb, self._meta = None, []

    def save(self) -> None:
        if self._emb is not None:
            np.save(self._emb_path, self._emb)
        self._meta_path.write_text(
            json.dumps(self._meta, ensure_ascii=False), encoding="utf-8"
        )

    # ---- build ----------------------------------------------------------
    def replace(self, embeddings: np.ndarray, metas: list[dict]) -> None:
        """Replace the whole index (full rebuild)."""
        emb = np.asarray(embeddings, dtype=np.float32)
        norms = np.linalg.norm(emb, axis=1, keepdims=True)
        norms[norms == 0] = 1.0
        self._emb = emb / norms
        self._meta = metas
        self.save()

    # ---- query ----------------------------------------------------------
    @property
    def size(self) -> int:
        return 0 if self._emb is None else int(self._emb.shape[0])

    def topics(self) -> list[str]:
        return sorted({m.get("topic", "") for m in self._meta if m.get("topic")})

    def search(
        self,
        query_vec: list[float] | np.ndarray,
        top_k: int = 6,
        allowed_topics: list[str] | None = None,
    ) -> list[dict]:
        """Return top_k chunks as dicts with a 'score' field. Optionally restrict to
        a set of allowed topics (lecturer scope rule)."""
        if self._emb is None or self.size == 0:
            return []

        q = np.asarray(query_vec, dtype=np.float32)
        n = np.linalg.norm(q)
        if n == 0:
            return []
        q = q / n

        scores = self._emb @ q  # cosine, since both normalized

        idx = np.arange(self.size)
        if allowed_topics:
            allowed = set(allowed_topics)
            mask = np.array([m.get("topic") in allowed for m in self._meta])
            idx = idx[mask]
            scores = scores[mask]
        if idx.size == 0:
            return []

        k = min(top_k, idx.size)
        top_local = np.argpartition(-scores, k - 1)[:k]
        top_local = top_local[np.argsort(-scores[top_local])]

        results = []
        for li in top_local:
            gi = int(idx[li])
            meta = dict(self._meta[gi])
            meta["score"] = float(scores[li])
            results.append(meta)
        return results
