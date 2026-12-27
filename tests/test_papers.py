import pytest

from app.db.connection import connect
from app.db.migrate import migrate
from app.models.paper import Paper
from app.repositories import papers as repo
from app.services import papers as service


@pytest.fixture
def db(tmp_path):
    conn = connect(tmp_path / "test.db")
    migrate(conn)
    yield conn
    conn.close()


def sample(**extra):
    data = {"exam": "MPSC Rajyaseva", "stage": "Prelims", "year": "2024",
            "name": "GS 1", "total_marks": "", **extra}
    return Paper(**data)


def test_create_list_and_update(db):
    paper_id = service.create(db, sample())
    assert paper_id == "MPSC-RAJYASEVA-PRELIMS-2024-GS-1"
    assert repo.list_all(db)[0]["entered"] == 0
    service.update(db, paper_id, sample(total_questions="100"))
    assert repo.get(db, paper_id)["total_questions"] == 100


def test_duplicate_is_refused(db):
    service.create(db, sample())
    with pytest.raises(ValueError):
        service.create(db, sample())