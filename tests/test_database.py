import sqlite3

import pytest

from app.db.connection import connect
from app.db.migrate import migrate
from app.repositories import stats


@pytest.fixture
def db(tmp_path):
    conn = connect(tmp_path / "test.db")
    migrate(conn)
    yield conn
    conn.close()


def test_new_database_is_empty_and_versioned(db):
    assert stats.counts(db) == {"papers": 0, "questions": 0}
    assert db.execute("PRAGMA user_version").fetchone()[0] == 1


def test_running_migrations_twice_is_safe(db):
    assert migrate(db) == 1


def test_question_needs_a_language(db):
    with pytest.raises(sqlite3.IntegrityError):
        db.execute("""INSERT INTO question(format, content)
                      VALUES ('direct', '{"foo": 1}')""")
