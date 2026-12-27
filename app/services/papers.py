import re
import sqlite3

from app.models.paper import Paper
from app.repositories import papers as repo


def make_id(p: Paper) -> str:
    """MPSC Rajyaseva, Prelims, 2024, GS 1 -> MPSC-RAJYASEVA-PRELIMS-2024-GS-1"""
    booklet = f"SET {p.booklet_set}" if p.booklet_set else None
    parts = [p.exam, p.stage, str(p.year), p.name, p.shift, booklet]
    text = "-".join(x for x in parts if x).upper()
    return re.sub(r"[^A-Z0-9]+", "-", text).strip("-")


def create(conn: sqlite3.Connection, p: Paper) -> str:
    p.id = p.id or make_id(p)
    if repo.get(conn, p.id):
        raise ValueError(f"A paper with ID {p.id} already exists.")
    with conn:  # commits, or rolls back on error
        repo.insert(conn, p.model_dump(mode="json"))
    return p.id


def update(conn: sqlite3.Connection, paper_id: str, p: Paper) -> None:
    p.id = paper_id  # the ID never changes after creation
    with conn:
        repo.update(conn, p.model_dump(mode="json"))