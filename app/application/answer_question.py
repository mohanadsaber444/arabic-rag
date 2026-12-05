from app.domain.models import Answer, RetrievedChunk
from app.generation.generator import AnswerGenerator
from app.retrieval.context import build_context
from app.retrieval.questions import split_questions
from app.retrieval.retriever import Retriever

_CONTEXT_CHUNKS = 6  # total chunks shared between the questions of one message


def _merge(per_question: list[list[RetrievedChunk]]) -> list[RetrievedChunk]:
    """Interleave hits by rank so every question gets its best chunks; drop duplicates."""
    seen: set[str] = set()
    merged: list[RetrievedChunk] = []
    for rank in range(max((len(h) for h in per_question), default=0)):
        for hits in per_question:
            if rank < len(hits) and hits[rank].chunk.id not in seen:
                seen.add(hits[rank].chunk.id)
                merged.append(hits[rank])
    return merged


class AnswerQuestion:
    def __init__(self, retriever: Retriever, generator: AnswerGenerator):
        self._retriever = retriever
        self._generator = generator

    def execute(
        self, collection: str, question: str, document_ids: list[str] | None = None
    ) -> Answer:
        parts = split_questions(question)
        if len(parts) == 1:
            hits = self._retriever.retrieve(collection, question, document_ids)
        else:
            limit = max(2, _CONTEXT_CHUNKS // len(parts))
            hits = _merge(
                [self._retriever.retrieve(collection, p, document_ids)[:limit] for p in parts]
            )
        if not hits:
            return self._generator.not_enough(question)
        context, used = build_context(hits)
        return self._generator.generate(question, context, used)
