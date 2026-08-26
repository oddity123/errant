"""Pydantic request/response models for the ERRANT HTTP API."""

from typing import List, Optional

from pydantic import BaseModel, Field


class SentencePair(BaseModel):
    """One original/corrected sentence pair to annotate."""

    id: Optional[str] = None
    original: str = Field(..., min_length=1)
    corrected: str = Field(..., min_length=1)


class AnnotateRequest(BaseModel):
    """Batch annotate request body."""

    sentences: List[SentencePair] = Field(..., min_length=1)
    tokenise: bool = True


class EditOut(BaseModel):
    """A single ERRANT edit."""

    o_start: int
    o_end: int
    o_str: str
    c_start: int
    c_end: int
    c_str: str
    type: str


class SentenceResult(BaseModel):
    """Annotation result for one sentence pair."""

    id: Optional[str] = None
    original: str
    corrected: str
    edits: List[EditOut] = Field(default_factory=list)
    error: Optional[str] = None


class AnnotateResponse(BaseModel):
    """Batch annotate response body."""

    results: List[SentenceResult]


class HealthResponse(BaseModel):
    """Health check response."""

    status: str
