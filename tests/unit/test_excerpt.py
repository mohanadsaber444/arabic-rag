from app.generation.excerpt import best_excerpt


def test_picks_the_sentence_with_the_price():
    text = "The company was founded in 2010. The Gold plan costs 350 dollars per month. Support is available daily."
    result = best_excerpt(text, "Gold plan costs 350 dollars", max_chars=60)
    assert "350" in result and "founded" not in result and "daily" not in result


def test_arabic_sentence_is_selected():
    text = "تأسست الشركة عام 2010. سعر الباقة الذهبية 350 دولارا شهريا. الدعم متاح يوميا."
    result = best_excerpt(text, "سعر الباقة الذهبية 350", max_chars=50)
    assert "350" in result and "تأسست" not in result


def test_no_match_returns_clipped_start():
    text = "The company was founded in 2010. Support is available daily."
    result = best_excerpt(text, "zzz", max_chars=30)
    assert result.startswith("The company") and len(result) <= 31
