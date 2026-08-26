"""Thin wrapper around ERRANT Annotator for the HTTP service."""

from typing import List, Optional

import errant
from errant.annotator import Annotator

from service.schemas import EditOut, SentencePair, SentenceResult


class AnnotatorService:
    """Loads ERRANT once and annotates sentence pairs."""

    def __init__(self) -> None:
        self._annotator: Optional[Annotator] = None

    @property
    def ready(self) -> bool:
        return self._annotator is not None

    def load(self, lang: str = "en") -> None:
        self._annotator = errant.load(lang)

    def annotate_pair(
        self, pair: SentencePair, tokenise: bool = True
    ) -> SentenceResult:
        if self._annotator is None:
            raise RuntimeError("Annotator is not loaded")

        try:
            orig = self._annotator.parse(pair.original, tokenise=tokenise)
            cor = self._annotator.parse(pair.corrected, tokenise=tokenise)
            edits = self._annotator.annotate(orig, cor)
            return SentenceResult(
                id=pair.id,
                original=pair.original,
                corrected=pair.corrected,
                edits=[
                    EditOut(
                        o_start=e.o_start,
                        o_end=e.o_end,
                        o_str=e.o_str,
                        c_start=e.c_start,
                        c_end=e.c_end,
                        c_str=e.c_str,
                        type=e.type,
                    )
                    for e in edits
                ],
            )
        except Exception as exc:  # noqa: BLE001 — per-item isolation for batch
            return SentenceResult(
                id=pair.id,
                original=pair.original,
                corrected=pair.corrected,
                edits=[],
                error=str(exc),
            )

    def annotate_batch(
        self, sentences: List[SentencePair], tokenise: bool = True
    ) -> List[SentenceResult]:
        return [self.annotate_pair(s, tokenise=tokenise) for s in sentences]
