from app.services import ai


def test_ai_output_is_cleaned_and_checked(monkeypatch):
    monkeypatch.setattr(ai, "call", lambda system, text: {
        "format": "direct", "stem": "Which vitamin?", "options": ["K", "Zinc"]})
    result = ai.structure("Which vitamin? (1) K (2) E", [])
    assert result["statements"] == ""
    assert "Zinc" in result["warning"]