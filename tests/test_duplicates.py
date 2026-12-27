import pytest

from app.db.connection import connect
from app.db.migrate import migrate
from app.models.paper import Paper
from app.models.question import QuestionEntry
from app.services import duplicates, papers, questions


def entry(stem, **extra):
    return QuestionEntry.model_validate({
        "number": "1", "format": "direct", "en_stem": stem,
        "en_opt1": "Mumbai", "en_opt2": "Pune", **extra})


def test_merge_and_shared_edit(tmp_path):
    db = connect(tmp_path / "t.db")
    migrate(db)
    stem = "Where was the first cotton mill started?"
    for paper_id, year in (("P1", 2023), ("P2", 2024)):
        papers.create(db, Paper(id=paper_id, exam="Test", year=year, name="GS"))
        questions.save(db, paper_id, entry(stem))
    found = duplicates.similar(db, "P2", 1)[1]
    duplicates.merge(db, "P2", 1, found[0]["id"])
    assert db.execute("SELECT COUNT(*) FROM question").fetchone()[0] == 1
    with pytest.raises(ValueError):
        questions.save(db, "P1", entry("New wording"), old_number=1)
    questions.save(db, "P1", entry("New wording", wording_mode="keep"), old_number=1)
    kept = db.execute("SELECT printed FROM appearance WHERE paper_id = 'P2'").fetchone()[0]
    assert "cotton" in kept
    db.close()