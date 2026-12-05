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


def test_each_source_has_an_excerpt():
    out = QueryOut.from_domain(Answer(text="text 1 [1]", sources=[hit(1)]))
    assert out.sources[0].excerpt


def test_claim_uses_only_sentences_citing_the_source():
    from app.application.excerpts import claim_for

    answer = "Gold costs 350 [1]. Support is daily [2]."
    assert "Support" not in claim_for(answer, 1) and "[" not in claim_for(answer, 1)
