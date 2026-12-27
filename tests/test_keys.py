import pytest

from app.db.connection import connect
from app.db.migrate import migrate
from app.models.paper import Paper
from app.models.question import QuestionEntry
from app.repositories import keys as repo
from app.services import keys, papers, questions


def test_answer_key(tmp_path):
    db = connect(tmp_path / "t.db")
    migrate(db)
    papers.create(db, Paper(id="P1", exam="Test", year=2024, name="GS"))
    questions.save(db, "P1", QuestionEntry.model_validate({
        "number": "1", "format": "direct", "en_stem": "Q?",
        "en_opt1": "A", "en_opt2": "B"}))
    keys.save(db, "P1", "final", "1 1,2")
    assert repo.as_text(db, "P1", "final") == "1 1,2"
    with pytest.raises(ValueError):
        keys.save(db, "P1", "final", "1 X\n9 1")
    assert repo.as_text(db, "P1", "final") == "1 1,2"
    db.close()