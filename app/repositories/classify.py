"""Topic, tags and difficulty of a question."""


def apply(conn, question_id, topic, tags, difficulty):
    parent = None
    for name in [x.strip() for x in (topic or "").split(">") if x.strip()]:
        row = conn.execute(
            "SELECT id FROM topic WHERE IFNULL(parent_id, 0) = ? AND name = ?",
            (parent or 0, name)).fetchone()
        parent = row[0] if row else conn.execute(
            "INSERT INTO topic (parent_id, name) VALUES (?, ?)",
            (parent, name)).lastrowid
    conn.execute("UPDATE question SET topic_id = ?, difficulty = ? WHERE id = ?",
                 (parent, difficulty, question_id))

    conn.execute("DELETE FROM question_tag WHERE question_id = ?", (question_id,))
    for name in [x.strip() for x in (tags or "").split(",") if x.strip()]:
        conn.execute("INSERT OR IGNORE INTO tag (name) VALUES (?)", (name,))
        conn.execute(
            "INSERT OR IGNORE INTO question_tag (question_id, tag_id) "
            "SELECT ?, id FROM tag WHERE name = ?", (question_id, name))


def topic_paths(conn):
    return conn.execute(
        "WITH RECURSIVE t(id, path) AS ("
        " SELECT id, name FROM topic WHERE parent_id IS NULL"
        " UNION ALL SELECT c.id, t.path || ' > ' || c.name"
        " FROM topic c JOIN t ON c.parent_id = t.id) "
        "SELECT id, path FROM t ORDER BY path").fetchall()


def load(conn, question_id):
    q = conn.execute("SELECT topic_id, difficulty FROM question WHERE id = ?",
                     (question_id,)).fetchone()
    paths = dict(topic_paths(conn))
    tags = conn.execute(
        "SELECT t.name FROM tag t JOIN question_tag qt ON qt.tag_id = t.id "
        "WHERE qt.question_id = ? ORDER BY t.name", (question_id,))
    return {"topic": paths.get(q["topic_id"], ""), "difficulty": q["difficulty"],
            "tags": ", ".join(r[0] for r in tags)}