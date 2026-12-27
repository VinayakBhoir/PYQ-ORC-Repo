import json
from difflib import SequenceMatcher

from app.repositories import duplicates as repo
from app.repositories import questions
from app.services.questions import search_text


def texts(content: str) -> dict:
    return {lang: search_text(w) for lang, w in json.loads(content).items()}


def similar(conn, paper_id, number):
    row = questions.get(conn, paper_id, number)
    if not row:
        return None, []
    mine = texts(row["printed"] or row["content"])
    words = [w.replace('"', "") for t in mine.values() for w in t.split() if len(w) > 3]
    if not words:
        return mine, []
    match = " OR ".join(f'"{w}"' for w in list(dict.fromkeys(words))[:40])
    found = []
    for question_id in repo.candidates(conn, match, row["question_id"]):
        other = repo.question(conn, question_id)
        theirs = texts(other["content"])
        score = max((SequenceMatcher(None, mine[x].lower(), theirs[x].lower()).ratio()
                     for x in mine if x in theirs), default=0)
        if score >= 0.5:
            found.append({"id": question_id, "score": round(score * 100),
                          "texts": theirs, "asked_in": other["asked_in"]})
    return mine, sorted(found, key=lambda x: -x["score"])[:5]


def merge(conn, paper_id, number, target_id):
    with conn:
        row = questions.get(conn, paper_id, number)
        target = repo.question(conn, target_id)
        if not row or not target:
            raise ValueError("Question not found.")
        old_id = row["question_id"]
        if old_id == target_id:
            return
        if repo.in_paper(conn, paper_id, target_id):
            raise ValueError("That question is already in this paper.")
        printed = row["printed"] or row["content"]
        mine, theirs = json.loads(printed), json.loads(target["content"])
        shared = [x for x in mine if x in theirs]
        same_options = bool(shared) and all(
            mine[x]["options"] == theirs[x]["options"] for x in shared)
        repo.relink(conn, paper_id, number, target_id,
                    None if mine == theirs else printed)
        if questions.times_used(conn, old_id) == 0:
            repo.absorb(conn, old_id, target_id, same_options)