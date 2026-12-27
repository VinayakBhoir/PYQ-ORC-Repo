import sqlite3

from app.models.paper import Paper

COLUMNS = list(Paper.model_fields)  # fixed names from our model, not user input


def insert(conn: sqlite3.Connection, data: dict) -> None:
    names = ", ".join(COLUMNS)
    marks = ", ".join(f":{c}" for c in COLUMNS)
    conn.execute(f"INSERT INTO paper ({names}) VALUES ({marks})", data)


def update(conn: sqlite3.Connection, data: dict) -> None:
    sets = ", ".join(f"{c} = :{c}" for c in COLUMNS if c != "id")
    conn.execute(f"UPDATE paper SET {sets} WHERE id = :id", data)


def get(conn: sqlite3.Connection, paper_id: str) -> dict | None:
    row = conn.execute("SELECT * FROM paper WHERE id = ?", (paper_id,)).fetchone()
    return dict(row) if row else None


def list_all(conn: sqlite3.Connection) -> list[dict]:
    rows = conn.execute(
        "SELECT p.*, COUNT(a.number) AS entered FROM paper p "
        "LEFT JOIN appearance a ON a.paper_id = p.id "
        "GROUP BY p.id ORDER BY p.year DESC, p.exam, p.stage, p.name"
    )
    return [dict(r) for r in rows]