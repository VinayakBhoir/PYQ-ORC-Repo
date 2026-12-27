from app.services import ocr


def test_parse_statements_and_options():
    result = ocr.parse("13. Observe:\na. Iron\nb. Gold\n"
                       "Answer Options:\n(1) only a\n(२) only b")
    assert result["stem"] == "Observe:"
    assert result["statements"] == "a. Iron\nb. Gold"
    assert result["options"] == ["only a", "only b"]