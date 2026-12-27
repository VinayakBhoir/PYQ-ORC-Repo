from app.db.connection import connect
from app.db.migrate import migrate
from app.models.paper import Paper
from app.models.question import QuestionEntry
from app.repositories import classify, search
from app.services import papers, questions


def test_topics_tags_and_search(tmp_path):
    db = connect(tmp_path / "t.db")
    migrate(db)
    papers.create(db, Paper(id="P1", exam="Test", year=2024, name="GS"))
    questions.save(db, "P1", QuestionEntry.model_validate({
        "number": "1", "format": "direct", "en_stem": "Cotton mill?",
        "en_opt1": "A", "en_opt2": "B",
        "topic": "History > Modern", "tags": "industry"}))
    subject = classify.topic_paths(db)[0]["id"]
    found = search.find(db, {"q": "cott", "topic": str(subject),
                             "tag": "Industry", "year": "2024"})
    assert len(found) == 1
    assert classify.load(db, 1)["topic"] == "History > Modern"
    db.close()