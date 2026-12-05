import hashlib
import threading
import time
import unicodedata
from collections import OrderedDict
from collections.abc import Callable

from app.domain.models import Answer
from app.domain.ports import DocumentRepo
from app.ingestion.normalize import normalize_for_embedding


def normalize_question(question: str) -> str:
    """Cache key form: ignore punctuation, extra spaces, case and Arabic diacritics."""
    text = normalize_for_embedding(question).casefold()
    text = "".join(" " if unicodedata.category(c).startswith("P") else c for c in text)
    return " ".join(text.split())


class CachedAnswerQuestion:
    """Caches answers per (collection, question, filters, documents state)."""

    def __init__(
        self,
        inner,
        repo: DocumentRepo,
        max_items: int = 200,
        ttl_seconds: float = 3600,
        clock: Callable[[], float] = time.monotonic,
    ):
        self._inner, self._repo = inner, repo
        self._max, self._ttl, self._clock = max_items, ttl_seconds, clock
        self._items: OrderedDict[tuple, tuple[float, Answer]] = OrderedDict()
        self._lock = threading.Lock()

    def _key(self, collection: str, question: str, document_ids: list[str] | None) -> tuple:
        docs = sorted((d.id, d.status.value) for d in self._repo.list(collection))
        signature = hashlib.sha256(repr(docs).encode()).hexdigest()
        normalized = normalize_question(question)
        return (collection, normalized, tuple(sorted(document_ids or [])), signature)

    def execute(
        self, collection: str, question: str, document_ids: list[str] | None = None
    ) -> Answer:
        key = self._key(collection, question, document_ids)
        now = self._clock()
        with self._lock:
            hit = self._items.get(key)
            if hit and now - hit[0] < self._ttl:
                self._items.move_to_end(key)
                return hit[1]
        answer = self._inner.execute(collection, question, document_ids)
        with self._lock:
            self._items[key] = (now, answer)
            self._items.move_to_end(key)
            while len(self._items) > self._max:
                self._items.popitem(last=False)
        return answer
