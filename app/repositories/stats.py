import sqlite3


def counts(conn: sqlite3.Connection) -> dict[str, int]:
    row = conn.execute(
        "SELECT (SELECT COUNT(*) FROM paper) AS papers,"
        "       (SELECT COUNT(*) FROM question) AS questions"
    ).fetchone()
    return dict(row)
