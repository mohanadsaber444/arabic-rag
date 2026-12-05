from app.application.cached_answer import normalize_question as n


def test_punctuation_and_spaces_are_ignored():
    variants = ["ما هي مدة الإشعار؟", "ما هي مدة الإشعار.", "ما  هي مدة   الإشعار!"]
    assert len({n(q) for q in variants}) == 1


def test_numbers_are_not_merged():
    assert n("3.5") != n("35")
