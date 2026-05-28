"""Student chat endpoint — Student feature #1 (chat with precise references)."""
from __future__ import annotations

import uuid

from fastapi import APIRouter, HTTPException

from app.agents import orchestrator, retrieval_agent
from app.api.schemas import ChatRequest, ChatResponse

router = APIRouter(prefix="/api", tags=["chat"])


@router.post("/chat", response_model=ChatResponse)
def chat(req: ChatRequest) -> ChatResponse:
    if not retrieval_agent.index_ready():
        raise HTTPException(
            status_code=503,
            detail="אינדקס החומר אינו מוכן. יש להריץ build_index או /api/admin/reindex.",
        )
    session_id = req.session_id or f"sess-{uuid.uuid4().hex[:12]}"
    result = orchestrator.handle(session_id, req.message.strip())
    return ChatResponse(session_id=session_id, **result)
