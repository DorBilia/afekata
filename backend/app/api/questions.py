"""Student practice — search exam questions by topic + optional AI hint."""
from __future__ import annotations

from fastapi import APIRouter, HTTPException, Query
from fastapi.responses import FileResponse

from app.agents import hint_agent, question_search_agent, solution_agent, test_retrieval_agent
from app.rag.question_image_ingest import resolve_image_path
from app.api.schemas import (
    QuestionHintRequest,
    QuestionHintResponse,
    QuestionSearchRequest,
    QuestionSearchResponse,
    QuestionSolutionRequest,
    QuestionSolutionResponse,
)

router = APIRouter(prefix="/api", tags=["questions"])


@router.post("/questions/search", response_model=QuestionSearchResponse)
def search_questions(req: QuestionSearchRequest) -> QuestionSearchResponse:
    if not test_retrieval_agent.index_ready():
        raise HTTPException(
            status_code=503,
            detail=(
                "אינדקס שאלות המבחן אינו מוכן. "
                "העלו קבצים ל-data/test_materials והריצו build_test_index או /api/admin/reindex-tests."
            ),
        )
    result = question_search_agent.run(req.query.strip())
    if not result.get("found"):
        return QuestionSearchResponse(
            found=False,
            message=result.get("message", "לא נמצאה שאלה מתאימה."),
        )
    return QuestionSearchResponse(
        found=True,
        question_text=result["question_text"],
        display_mode=result.get("display_mode"),
        image_url=result.get("image_url"),
        image_file=result.get("image_file"),
        question_title=result.get("question_title"),
        source_file=result["source_file"],
        page=result.get("page"),
        topic=result["topic"],
        question_id=result["question_id"],
        score=result.get("score"),
        confidence=result.get("confidence"),
        is_multiple_choice=result.get("is_multiple_choice"),
    )


@router.get("/questions/image")
def question_image(
    topic: str = Query(..., min_length=1),
    file: str = Query(..., min_length=1),
) -> FileResponse:
    path = resolve_image_path(topic.strip(), file.strip())
    if not path:
        raise HTTPException(status_code=404, detail="תמונת השאלה לא נמצאה.")
    media = {
        ".png": "image/png",
        ".jpg": "image/jpeg",
        ".jpeg": "image/jpeg",
        ".webp": "image/webp",
        ".gif": "image/gif",
    }.get(path.suffix.lower(), "application/octet-stream")
    return FileResponse(path, media_type=media)


@router.post("/questions/hint", response_model=QuestionHintResponse)
def question_hint(req: QuestionHintRequest) -> QuestionHintResponse:
    hint = hint_agent.run(req.question_text.strip())
    return QuestionHintResponse(hint=hint)


@router.post("/questions/solution", response_model=QuestionSolutionResponse)
def question_solution(req: QuestionSolutionRequest) -> QuestionSolutionResponse:
    result = solution_agent.run(
        req.question_text.strip(),
        topic=req.topic,
        image_file=req.image_file,
    )
    if not result.get("found"):
        return QuestionSolutionResponse(
            found=False,
            message=result.get("message", "לא נמצא פתרון."),
        )
    return QuestionSolutionResponse(
        found=True,
        solution_text=result["solution_text"],
        source_file=result.get("source_file"),
        page=result.get("page"),
        topic=result.get("topic"),
    )
