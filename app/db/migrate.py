"""Applies numbered SQL files (001_..., 002_...) that have not run yet."""
import sqlite3

from app import config
from app.db.connection import connect


def migrate(conn: sqlite3.Connection) -> int:
    """Bring the database up to date and return its version."""
    version = conn.execute("PRAGMA user_version").fetchone()[0]
    for file in sorted(config.MIGRATIONS_DIR.glob("*.sql")):
        number = int(file.name.split("_")[0])
        if number <= version:
            continue
        sql = file.read_text(encoding="utf-8")
        try:
            # All or nothing: a failed file leaves the database unchanged
            conn.executescript(
                f"BEGIN;\n{sql}\nPRAGMA user_version = {number};\nCOMMIT;"
            )
        except sqlite3.Error:
            conn.rollback()
            raise
        version = number
    return version


if __name__ == "__main__":
    db = connect()
    try:
        print(f"Database ready at version {migrate(db)}: {config.DB_PATH}")
    finally:
        db.close()
