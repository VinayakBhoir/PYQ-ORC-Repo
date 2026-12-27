import pytest

from app import config
from app.db.connection import connect
from app.db.migrate import migrate
from app.models.paper import Paper
from app.models.question import QuestionEntry
from app.repositories import questions as repo
from app.services import images, papers, questions


@pytest.fixture
def db(tmp_path):
    conn = connect(tmp_path / "test.db")
    migrate(conn)
    papers.create(conn, Paper(id="P1", exam="Test", year=2024, name="GS"))
    yield conn
    conn.close()


def round_trip(db, data):
    questions.save(db, "P1", QuestionEntry.model_validate(data))
    row = repo.get(db, "P1", 1)
    return questions.to_form(row, repo.answers(db, row["question_id"]))


def test_match_question(db):
    values = round_trip(db, {
        "number": "1", "format": "match", "en_stem": "Match:",
        "en_list1": "a. One\nb. Two", "en_list2": "I. 1870\nII. 1875",
        "en_list2_title": "Years", "en_opt1": "I II", "en_opt2": "II I"})
    assert values["en_list2"] == "I. 1870\nII. 1875"
    assert values["en_list2_title"] == "Years"


def test_image_options(db):
    first, second = "a" * 32 + ".png", "b" * 32 + ".png"
    values = round_trip(db, {
        "number": "1", "format": "figure", "en_stem": "Which figure?",
        "img_opt1": first, "img_opt2": second, "correct": ["2"]})
    assert values["img_opt2"] == second
    assert values["en_opt1"] == ""


def test_only_real_images_are_saved(tmp_path, monkeypatch):
    monkeypatch.setattr(config, "IMAGES_DIR", tmp_path)
    assert images.save(b"\x89PNG\r\n\x1a\nrest").endswith(".png")
    with pytest.raises(ValueError):
        images.save(b"<script>")