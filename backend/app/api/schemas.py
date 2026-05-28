"""Pydantic request/response models for the API (the contract BASE44 consumes)."""
from __future__ import annotations

from pydantic import BaseModel, Field


# ---- chat ----
class ChatRequest(BaseModel):
    message: str = Field(..., min_length=1)
    session_id: str | None = None


class Reference(BaseModel):
    n: int
    source_file: str
    page: int
    topic: str
    score: float


class ChatResponse(BaseModel):
    session_id: str
    answer: str
    references: list[Reference]
    intent: str
    topic: str | None = None
    difficulty: int | None = None
    out_of_scope: bool = False


# ---- lecturer policy ----
class PolicyPatch(BaseModel):
    allowed_topics: list[str] | None = None
    allow_final_answers: bool | None = None
    source_preference: str | None = None  # material | book | recording
    custom_instructions: str | None = None


# ---- assignments ----
class AssignmentText(BaseModel):
    title: str = Field(..., min_length=1)
    content: str = Field(..., min_length=1)


# ---- practice question search ----
class QuestionSearchRequest(BaseModel):
    query: str = Field(..., min_length=1)


class QuestionSearchResponse(BaseModel):
    found: bool
    question_text: str | None = None
    display_mode: str | None = None  # "image" | "text"
    image_url: str | None = None
    image_file: str | None = None
    question_title: str | None = None
    source_file: str | None = None
    page: int | None = None
    topic: str | None = None
    question_id: str | None = None
    score: float | None = None
    confidence: str | None = None
    is_multiple_choice: bool | None = None
    message: str | None = None


class QuestionHintRequest(BaseModel):
    question_id: str = Field(..., min_length=1)
    question_text: str = Field(..., min_length=1)


class QuestionHintResponse(BaseModel):
    hint: str


class QuestionSolutionRequest(BaseModel):
    question_id: str = Field(..., min_length=1)
    question_text: str = Field(..., min_length=1)
    topic: str | None = None
    image_file: str | None = None


class QuestionSolutionResponse(BaseModel):
    found: bool
    solution_text: str | None = None
    source_file: str | None = None
    page: int | None = None
    topic: str | None = None
    message: str | None = None
