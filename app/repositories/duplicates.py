def candidates(conn, match, exclude_id):
    rows = conn.execute(
        "SELECT question_id FROM question_search WHERE question_search MATCH ? "
        "AND question_id != ? ORDER BY rank LIMIT 60", (match, exclude_id))
    return list(dict.fromkeys(r[0] for r in rows))


def question(conn, question_id):
    return conn.execute(
        "SELECT q.id, q.content, h.asked_in FROM question q "
        "LEFT JOIN question_history h ON h.question_id = q.id WHERE q.id = ?",
        (question_id,)).fetchone()


def in_paper(conn, paper_id, question_id):
    return conn.execute("SELECT 1 FROM appearance WHERE paper_id = ? AND question_id = ?",
                        (paper_id, question_id)).fetchone() is not None


def relink(conn, paper_id, number, question_id, printed):
    conn.execute("UPDATE appearance SET question_id = ?, printed = ? "
                 "WHERE paper_id = ? AND number = ?",
                 (question_id, printed, paper_id, number))


def absorb(conn, old_id, new_id, same_options):
    """Move useful details to the kept question, then delete the old one."""
    conn.execute("INSERT OR IGNORE INTO question_tag (question_id, tag_id) "
                 "SELECT ?, tag_id FROM question_tag WHERE question_id = ?", (new_id, old_id))
    for col in ["topic_id", "difficulty"] + (["explanation"] if same_options else []):
        conn.execute(f"UPDATE question SET {col} = COALESCE({col}, "
                     f"(SELECT {col} FROM question WHERE id = ?)) WHERE id = ?",
                     (old_id, new_id))
    if same_options:
        conn.execute(
            "INSERT INTO question_answer SELECT ?, option_no FROM question_answer "
            "WHERE question_id = ? AND NOT EXISTS "
            "(SELECT 1 FROM question_answer WHERE question_id = ?)",
            (new_id, old_id, new_id))
    conn.execute("DELETE FROM question_search WHERE question_id = ?", (old_id,))
    conn.execute("DELETE FROM question WHERE id = ?", (old_id,))


def keep_old_wording(conn, question_id, content, paper_id, number):
    conn.execute(
        "UPDATE appearance SET printed = ? WHERE question_id = ? AND printed IS NULL "
        "AND NOT (paper_id = ? AND number = ?)", (content, question_id, paper_id, number))