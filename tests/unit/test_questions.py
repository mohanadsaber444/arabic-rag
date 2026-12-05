from app.retrieval.questions import split_questions


def test_two_arabic_questions():
    text = "كم سعر الباقة الذهبية؟ وما مدة الإشعار؟"
    assert split_questions(text) == ["كم سعر الباقة الذهبية؟", "وما مدة الإشعار؟"]


def test_two_english_questions():
    assert len(split_questions("What is the price? How long is the notice?")) == 2


def test_single_question_stays_whole():
    assert split_questions("كم سعر الباقة؟") == ["كم سعر الباقة؟"]


def test_repeated_marks_are_not_a_new_question():
    assert len(split_questions("ما هو السعر؟؟")) == 1


def test_text_without_mark_is_unchanged():
    assert split_questions("اشرح لي الباقات") == ["اشرح لي الباقات"]


def test_more_than_four_are_merged_into_the_last():
    text = " ".join(f"سؤال رقم {n} هنا؟" for n in range(6))
    parts = split_questions(text)
    assert len(parts) == 4 and "5" in parts[-1]
