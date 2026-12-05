from app.api.schemas import QueryOut
from app.domain.models import Answer, Chunk, RetrievedChunk


def hit(n: int) -> RetrievedChunk:
    chunk = Chunk(
        id=f"c{n}",
        document_id="d",
        document_version=1,
        collection="t",
        filename="f.pdf",
        ordinal=n,
        page=n,
        text=f"text {n}",
    )
    return RetrievedChunk(chunk=chunk, score=0.5)


def test_only_cited_sources_keep_their_original_numbers():
    answer = Answer(text="A [3] and B [1]", sources=[hit(1), hit(2), hit(3)])
    assert [s.index for s in QueryOut.from_domain(answer).sources] == [1, 3]


def test_without_markers_all_sources_are_kept():
    answer = Answer(text="UNVERIFIED", grounded=False, sources=[hit(1), hit(2)])
    assert len(QueryOut.from_domain(answer).sources) == 2
