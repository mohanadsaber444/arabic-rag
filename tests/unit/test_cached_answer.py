from app.application.cached_answer import CachedAnswerQuestion
from app.domain.models import Answer, Document


class FakeInner:
    def __init__(self):
        self.calls = 0

    def execute(self, collection, question, document_ids=None):
        self.calls += 1
        return Answer(text=f"answer {self.calls}")


class FakeRepo:
    def __init__(self):
        self.docs = []

    def list(self, collection):
        return [d for d in self.docs if d.collection == collection]


def make_doc(doc_id, collection="c"):
    return Document(id=doc_id, collection=collection, filename="f.txt", content_hash=doc_id)


def build(ttl=3600):
    inner, repo, now = FakeInner(), FakeRepo(), [0.0]
    cache = CachedAnswerQuestion(inner, repo, ttl_seconds=ttl, clock=lambda: now[0])
    return cache, inner, repo, now


def test_same_question_is_served_from_cache():
    cache, inner, _, _ = build()
    first = cache.execute("c", "كم مدة الإشعار؟")
    second = cache.execute("c", "  كم  مدة الإشعار؟ ")
    assert inner.calls == 1 and first is second


def test_collections_do_not_share_cache():
    cache, inner, _, _ = build()
    cache.execute("a", "q")
    cache.execute("b", "q")
    assert inner.calls == 2


def test_changing_documents_invalidates_cache():
    cache, inner, repo, _ = build()
    cache.execute("c", "q")
    repo.docs.append(make_doc("d1"))
    cache.execute("c", "q")
    assert inner.calls == 2


def test_entry_expires_after_ttl():
    cache, inner, _, now = build(ttl=10)
    cache.execute("c", "q")
    now[0] = 11
    cache.execute("c", "q")
    assert inner.calls == 2
