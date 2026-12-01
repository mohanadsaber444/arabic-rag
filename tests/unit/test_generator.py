from app.domain.models import Chunk, RetrievedChunk
from app.generation.generator import AnswerGenerator


class FakeLLM:
    def __init__(self, reply: str):
        self.reply, self.calls = reply, 0

    def generate(self, system: str, prompt: str) -> str:
        self.calls += 1
        return self.reply


def make_hit(text: str = "The notice period is 30 days.") -> RetrievedChunk:
    chunk = Chunk(
        id="c1",
        document_id="d1",
        document_version=1,
        collection="t",
        filename="policy.pdf",
        ordinal=0,
        page=2,
        text=text,
    )
    return RetrievedChunk(chunk=chunk, score=0.9)


def test_valid_citation_is_kept():
    answer = AnswerGenerator(FakeLLM("The notice period is 30 days [1].")).generate(
        "q", "ctx", [make_hit()]
    )
    assert answer.grounded and answer.citations[0].page == 2


def test_invented_citation_is_dropped():
    answer = AnswerGenerator(FakeLLM("Thirty days [7].")).generate("q", "ctx", [make_hit()])
    assert answer.citations == [] and not answer.grounded


def test_invented_number_marks_answer_ungrounded():
    answer = AnswerGenerator(FakeLLM("The notice period is 90 days [1].")).generate(
        "q", "ctx", [make_hit()]
    )
    assert not answer.grounded


def test_sentinel_returns_not_enough():
    answer = AnswerGenerator(FakeLLM("INSUFFICIENT_CONTEXT")).generate(
        "What is the capital?", "ctx", [make_hit()]
    )
    assert not answer.grounded and answer.citations == []


def test_sentinel_answers_in_the_question_language():
    answer = AnswerGenerator(FakeLLM("INSUFFICIENT_CONTEXT")).generate(
        "ما هي العاصمة؟", "ctx", [make_hit()]
    )
    assert "المستندات" in answer.text and not answer.grounded


def test_computed_numbers_on_an_equation_line_are_not_flagged():
    hit = make_hit("The fee is 10 and the tax is 20.")
    reply = "The fee is 10 and the tax is 20 [1].\nTotal: 10 + 20 = 30"
    assert AnswerGenerator(FakeLLM(reply)).generate("q", "ctx", [hit]).grounded


def test_invented_numbers_outside_equation_lines_are_still_flagged():
    hit = make_hit("The fee is 10 and the tax is 20.")
    reply = "The fee is 99 [1].\nTotal: 10 + 20 = 30"
    assert not AnswerGenerator(FakeLLM(reply)).generate("q", "ctx", [hit]).grounded


def test_answer_without_a_valid_citation_is_not_shown():
    answer = AnswerGenerator(FakeLLM("HACKED")).generate("q", "ctx", [make_hit()])
    assert "HACKED" not in answer.text and not answer.grounded and answer.citations == []
