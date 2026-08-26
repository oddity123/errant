"""FastAPI application exposing ERRANT as a batch HTTP API."""

from contextlib import asynccontextmanager

from fastapi import FastAPI, HTTPException

from service.annotator_service import AnnotatorService
from service.schemas import (
    AnnotateRequest,
    AnnotateResponse,
    HealthResponse,
)

annotator_service = AnnotatorService()


@asynccontextmanager
async def lifespan(_app: FastAPI):
    annotator_service.load("en")
    yield


app = FastAPI(
    title="ERRANT Annotation Service",
    description=(
        "Batch grammatical error classification for original/corrected "
        "English sentence pairs (ERRANT)."
    ),
    version="1.0.0",
    lifespan=lifespan,
)


@app.get("/health", response_model=HealthResponse)
def health() -> HealthResponse:
    if not annotator_service.ready:
        raise HTTPException(status_code=503, detail="Annotator not ready")
    return HealthResponse(status="ok")


@app.post("/v1/annotate", response_model=AnnotateResponse)
def annotate(body: AnnotateRequest) -> AnnotateResponse:
    if not annotator_service.ready:
        raise HTTPException(status_code=503, detail="Annotator not ready")
    results = annotator_service.annotate_batch(
        body.sentences, tokenise=body.tokenise
    )
    return AnnotateResponse(results=results)
