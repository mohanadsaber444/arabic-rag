from app.domain.models import Chunk, RetrievedChunk
from app.retrieval.retriever import Retriever


class FakeEmbedder:
    model_name = "fake"
    dimension = 2

    def embed_texts(self, texts):
        return [[1.0, 0.0] for _ in texts]

    def embed_query(self, text):
        return [1.0, 0.0]


class FakeStore:
    def __init__(self, scores):
        self.scores = scores

    def search(self, collection, vector, top_k, document_ids=None):
        return [
            RetrievedChunk(
                chunk=Chunk(
                    id=str(i),
                    document_id="d",
                    document_version=1,
                    collection=collection,
                    filename="f.pdf",
                    ordinal=i,
                    text="t",
                ),
                score=s,
            )
            for i, s in enumerate(self.scores[:top_k])
        ]


def retrieve(scores, **kwargs):
    return Retriever(FakeEmbedder(), FakeStore(scores), **kwargs).retrieve("c", "q")


def test_cutoff_disabled_keeps_all():
    assert len(retrieve([0.6, 0.55, 0.3, 0.2], top_k=4)) == 4


def test_cutoff_drops_weak_candidates():
    assert len(retrieve([0.6, 0.55, 0.3, 0.2], top_k=4, rel_cutoff=0.8)) == 2


def test_best_hit_is_always_kept():
    assert len(retrieve([0.4], top_k=4, rel_cutoff=0.99)) == 1
