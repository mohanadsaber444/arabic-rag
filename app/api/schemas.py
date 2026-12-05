import re

from pydantic import BaseModel, Field

from app.application.excerpts import source_excerpt
from app.domain.models import Answer, Document

_MARKER = re.compile(r"\[(\d+)\]")


class DocumentOut(BaseModel):
    id: str
    filename: str
    version: int
    status: str
    error: str | None = None

    @classmethod
    def from_domain(cls, d: Document) -> "DocumentOut":
        return cls(
            id=d.id, filename=d.filename, version=d.version, status=d.status.value, error=d.error
        )


class QueryIn(BaseModel):
    question: str = Field(min_length=1, max_length=2000)
    document_ids: list[str] | None = None


class CitationOut(BaseModel):
    filename: str
    page: int | None
    quote: str


class SourceOut(BaseModel):
    index: int
    filename: str
    page: int | None
    score: float
    text: str
    excerpt: str


class QueryOut(BaseModel):
    answer: str
    grounded: bool
    citations: list[CitationOut]
    sources: list[SourceOut]

    @classmethod
    def from_domain(cls, a: Answer) -> "QueryOut":
        numbered = list(enumerate(a.sources, start=1))
        cited = {int(m) for m in _MARKER.findall(a.text)}
        shown = [(i, s) for i, s in numbered if i in cited] or numbered
        return cls(
            answer=a.text,
            grounded=a.grounded,
            citations=[
                CitationOut(filename=c.filename, page=c.page, quote=c.quote) for c in a.citations
            ],
            sources=[
                SourceOut(
                    index=i,
                    filename=s.chunk.filename,
                    page=s.chunk.page,
                    score=round(s.score, 4),
                    text=s.chunk.text,
                    excerpt=source_excerpt(a.text, i, s.chunk.text),
                )
                for i, s in shown
            ],
        )
