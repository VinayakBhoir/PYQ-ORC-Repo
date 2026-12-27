import json
import sqlite3


def next_number(conn, paper_id: str) -> int:
    return conn.execute(
        "SELECT COALESCE(MAX(number), 0) + 1 FROM appearance WHERE paper_id = ?",
        (paper_id,)).fetchone()[0]


def list_for_paper(conn, paper_id: str) -> list[dict]:
    rows = conn.execute(
        "SELECT a.number, a.display_no, a.status, q.format, q.content "
        "FROM appearance a JOIN question q ON q.id = a.question_id "
        "WHERE a.paper_id = ? ORDER BY a.number", (paper_id,))
    result = []
    for row in rows:
        content = json.loads(row["content"])
        wording = content.get("en") or next(iter(content.values()))
        result.append({**dict(row), "preview": wording["blocks"][0]["value"][:90]})
    return result


def get(conn, paper_id: str, number: int) -> dict | None:
    row = conn.execute(
        "SELECT a.*, q.format, q.content, q.explanation "
        "FROM appearance a JOIN question q ON q.id = a.question_id "
        "WHERE a.paper_id = ? AND a.number = ?", (paper_id, number)).fetchone()
    return dict(row) if row else None


def answers(conn, question_id: int) -> list[int]:
    rows = conn.execute(
        "SELECT option_no FROM question_answer WHERE question_id = ?", (question_id,))
    return [r[0] for r in rows]


def times_used(conn, question_id: int) -> int:
    return conn.execute(
        "SELECT COUNT(*) FROM appearance WHERE question_id = ?",
        (question_id,)).fetchone()[0]


def insert_question(conn, fmt: str, content: str, explanation: str | None) -> int:
    cur = conn.execute(
        "INSERT INTO question (format, content, explanation) VALUES (?, ?, ?)",
        (fmt, content, explanation))
    return cur.lastrowid


def update_question(conn, question_id, fmt, content, explanation) -> None:
    conn.execute(
        "UPDATE question SET format = ?, content = ?, explanation = ?, "
        "updated_at = CURRENT_TIMESTAMP WHERE id = ?",
        (fmt, content, explanation, question_id))


def insert_appearance(conn, data: dict) -> None:
    conn.execute(
        "INSERT INTO appearance (paper_id, question_id, number, page, display_no, "
        "section, status, notes, printed_languages, image_file) VALUES (:paper_id, "
        ":question_id, :number, :page, :display_no, :section, :status, :notes, "
        ":printed_languages, :image_file)",
        data)


def update_appearance(conn, old_number: int, data: dict) -> None:
    conn.execute(
        "UPDATE appearance SET number = :number, page = :page, "
        "display_no = :display_no, section = :section, status = :status, "
        "notes = :notes, printed_languages = :printed_languages, "
        "image_file = :image_file "
        "WHERE paper_id = :paper_id AND number = :old_number",
        {**data, "old_number": old_number})


def set_answers(conn, question_id: int, options: list[int]) -> None:
    conn.execute("DELETE FROM question_answer WHERE question_id = ?", (question_id,))
    conn.executemany(
        "INSERT INTO question_answer (question_id, option_no) VALUES (?, ?)",
        [(question_id, n) for n in sorted(set(options))])


def index_for_search(conn, question_id: int, bodies: dict[str, str]) -> None:
    conn.execute("DELETE FROM question_search WHERE question_id = ?", (question_id,))
    conn.executemany(
        "INSERT INTO question_search (question_id, language, body) VALUES (?, ?, ?)",
        [(question_id, lang, body) for lang, body in bodies.items()])