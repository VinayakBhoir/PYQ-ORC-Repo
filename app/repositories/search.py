import json


def find(conn, f):
    where, args = ["1"], []

    words = f.get("q", "").split()
    if words:
        match = " ".join('"' + w.replace('"', '""') + '"*' for w in words)
        where.append("q.id IN (SELECT question_id FROM question_search "
                     "WHERE question_search MATCH ?)")
        args.append(match)

    paper = [(col, f[col]) for col in ("exam", "year") if f.get(col)]
    if paper:
        cond = " AND ".join(f"p.{col} = ?" for col, _ in paper)
        where.append("EXISTS (SELECT 1 FROM appearance x JOIN paper p ON p.id = x.paper_id "
                     f"WHERE x.question_id = q.id AND {cond})")
        args += [value for _, value in paper]

    if f.get("topic"):  # includes all subtopics
        where.append(
            "q.topic_id IN (WITH RECURSIVE s(id) AS (SELECT CAST(? AS INTEGER) "
            "UNION SELECT t.id FROM topic t JOIN s ON t.parent_id = s.id) "
            "SELECT id FROM s)")
        args.append(f["topic"])

    for col in ("format", "difficulty"):
        if f.get(col):
            where.append(f"q.{col} = ?")
            args.append(f[col])

    if f.get("tag"):
        where.append("EXISTS (SELECT 1 FROM question_tag qt JOIN tag t ON t.id = qt.tag_id "
                     "WHERE qt.question_id = q.id AND t.name = ?)")
        args.append(f["tag"])

    rows = conn.execute(
        "SELECT q.content, q.format, h.times_asked, h.asked_in, a.paper_id, a.number "
        "FROM question q JOIN question_history h ON h.question_id = q.id "
        "JOIN appearance a ON a.rowid = "
        "(SELECT rowid FROM appearance WHERE question_id = q.id LIMIT 1) "
        f"WHERE {' AND '.join(where)} ORDER BY h.times_asked DESC, q.id LIMIT 100",
        args)

    results = []
    for row in rows:
        content = json.loads(row["content"])
        wording = content.get("en") or next(iter(content.values()))
        results.append({**dict(row), "preview": wording["blocks"][0]["value"][:200]})
    return results


def choices(conn):
    def column(sql):
        return [r[0] for r in conn.execute(sql)]
    return {
        "exams": column("SELECT DISTINCT exam FROM paper ORDER BY exam"),
        "years": column("SELECT DISTINCT year FROM paper ORDER BY year DESC"),
        "tags": column("SELECT name FROM tag ORDER BY name"),
    }