import json


def question_info(conn, paper_id, number):
    row = conn.execute(
        "SELECT a.question_id, q.content FROM appearance a "
        "JOIN question q ON q.id = a.question_id "
        "WHERE a.paper_id = ? AND a.number = ?", (paper_id, number)).fetchone()
    if not row:
        return None
    wording = next(iter(json.loads(row["content"]).values()))
    return row["question_id"], len(wording["options"])


def set_key(conn, paper_id, number, key_type, options):
    conn.execute("DELETE FROM appearance_key WHERE paper_id = ? AND number = ? "
                 "AND key_type = ?", (paper_id, number, key_type))
    conn.executemany("INSERT INTO appearance_key VALUES (?, ?, ?, ?)",
                     [(paper_id, number, key_type, n) for n in options])


def set_cancelled(conn, paper_id, number, value):
    conn.execute("UPDATE appearance SET cancelled = ? WHERE paper_id = ? AND number = ?",
                 (value, paper_id, number))


def as_text(conn, paper_id, key_type):
    keys = {}
    for row in conn.execute(
            "SELECT number, option_no FROM appearance_key WHERE paper_id = ? "
            "AND key_type = ? ORDER BY number, option_no", (paper_id, key_type)):
        keys.setdefault(row["number"], []).append(str(row["option_no"]))
    if key_type == "final":
        for row in conn.execute("SELECT number FROM appearance "
                                "WHERE paper_id = ? AND cancelled = 1", (paper_id,)):
            keys[row["number"]] = ["X"]
    return "\n".join(f"{n} {','.join(v)}" for n, v in sorted(keys.items()))