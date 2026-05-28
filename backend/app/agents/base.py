"""Shared OpenAI plumbing for all agents.

One lazily-created client. Two helpers: structured JSON calls (for router / policy /
difficulty agents that return machine-readable fields) and plain-text/embedding calls.
"""
from __future__ import annotations

import json
import logging
from functools import lru_cache

from openai import OpenAI

from app.config import settings

logger = logging.getLogger("afekata.agents")


@lru_cache(maxsize=1)
def client() -> OpenAI:
    return OpenAI(api_key=settings.openai_api_key)


def chat_json(
    system: str,
    user: str,
    *,
    model: str | None = None,
    temperature: float = 0.2,
    max_tokens: int = 1500,
) -> dict:
    """Call the chat model and parse a JSON object response."""
    resp = client().chat.completions.create(
        model=model or settings.chat_model,
        temperature=temperature,
        max_tokens=max_tokens,
        response_format={"type": "json_object"},
        messages=[
            {"role": "system", "content": system},
            {"role": "user", "content": user},
        ],
    )
    raw = resp.choices[0].message.content or "{}"
    try:
        return json.loads(raw)
    except json.JSONDecodeError:
        logger.warning("Non-JSON from model, returning empty: %s", raw[:200])
        return {}


def embed(text: str) -> list[float]:
    resp = client().embeddings.create(model=settings.embed_model, input=text)
    return resp.data[0].embedding


def chat_text(
    system: str,
    user: str,
    *,
    model: str | None = None,
    temperature: float = 0.4,
    max_tokens: int = 400,
) -> str:
    """Plain-text chat completion (no JSON mode)."""
    resp = client().chat.completions.create(
        model=model or settings.chat_model,
        temperature=temperature,
        max_tokens=max_tokens,
        messages=[
            {"role": "system", "content": system},
            {"role": "user", "content": user},
        ],
    )
    return (resp.choices[0].message.content or "").strip()
