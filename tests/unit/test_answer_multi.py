from app.application.answer_question import AnswerQuestion
from app.domain.models import Answer, Chunk, RetrievedChunk


def hit(cid: str, ordinal: int = 0) -> RetrievedChunk:
    chunk = Chunk(
        id=cid,
        document_id="d",
        document_version=1,
        collection="c",
        filename="f.pdf",
        ordinal=ordinal,
        page=1,
        text=f"text {cid}",
    )
    return RetrievedChunk(chunk=chunk, score=0.5)


class FakeRetriever:
    def __init__(self, by_question):
        self.by_question, self.calls = by_question, []

    def retrieve(self, collection, question, document_ids=None):
        self.calls.append(question)
        return self.by_question.get(question, [])


class FakeGenerator:
    def generate(self, question, context, sources):
        return Answer(text="ok", sources=sources)

    def not_enough(self, question):
        return Answer(text="no", grounded=False)


Q1, Q2 = "سؤال أول هنا؟", "سؤال ثان هنا؟"


def test_each_question_is_retrieved_separately():
    retriever = FakeRetriever({Q1: [hit("a", 0)], Q2: [hit("b", 1)]})
    answer = AnswerQuestion(retriever, FakeGenerator()).execute("c", f"{Q1} {Q2}")
    assert retriever.calls == [Q1, Q2]
    assert {s.chunk.id for s in answer.sources} == {"a", "b"}


def test_single_question_is_retrieved_whole():
    retriever = FakeRetriever({Q1: [hit("a")]})
    AnswerQuestion(retriever, FakeGenerator()).execute("c", Q1)
    assert retriever.calls == [Q1]


def test_shared_chunk_is_not_duplicated():
    retriever = FakeRetriever({Q1: [hit("a", 0)], Q2: [hit("a", 0), hit("b", 1)]})
    answer = AnswerQuestion(retriever, FakeGenerator()).execute("c", f"{Q1} {Q2}")
    assert sorted(s.chunk.id for s in answer.sources) == ["a", "b"]


def test_no_hits_for_any_question_refuses():
    answer = AnswerQuestion(FakeRetriever({}), FakeGenerator()).execute("c", f"{Q1} {Q2}")
    assert not answer.grounded
