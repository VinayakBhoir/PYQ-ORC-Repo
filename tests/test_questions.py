import pytest

from app.db.connection import connect
from app.db.migrate import migrate
from app.models.paper import Paper
from app.models.question import QuestionEntry
from app.repositories import questions as repo
from app.services import papers, questions


@pytest.fixture
def db(tmp_path):
    conn = connect(tmp_path / "test.db")
    migrate(conn)
    papers.create(conn, Paper(id="P1", exam="Test", year=2024, name="GS"))
    yield conn
    conn.close()


def form(**extra):
    data = {"number": "1", "format": "statements", "en_stem": "Choose:",
            "en_statements": "a. One\r\nb. Two", "en_opt1": "Only a",
            "en_opt2": "Only b", "correct": ["2"], "printed": [], **extra}
    return QuestionEntry.model_validate(data)


def test_save_search_and_edit(db):
    questions.save(db, "P1", form())
    row = repo.get(db, "P1", 1)
    values = questions.to_form(row, repo.answers(db, row["question_id"]))
    assert values["en_statements"] == "a. One\nb. Two"
    assert values["correct"] == ["2"]

    questions.save(db, "P1", form(en_stem="Select:"), old_number=1)
    found = db.execute("SELECT COUNT(*) FROM question_search "
                       "WHERE question_search MATCH 'Select'").fetchone()[0]
    assert found == 1


def test_duplicate_number_leaves_nothing_behind(db):
    questions.save(db, "P1", form())
    with pytest.raises(ValueError):
        questions.save(db, "P1", form())
    assert db.execute("SELECT COUNT(*) FROM question").fetchone()[0] == 1


@pytest.mark.parametrize("bad", [
    {"en_opt1": ""}, {"correct": ["4"]}, {"mr_stem": "प्रश्न"},
])
def test_bad_input_is_refused(bad):
    with pytest.raises(ValueError):
        form(**bad)