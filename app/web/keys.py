import sqlite3

from fastapi import APIRouter, Depends, Request

from app.db.connection import get_db
from app.repositories import keys as repo
from app.services import keys as service
from app.web.questions import find_paper
from app.web.routes import templates

router = APIRouter(prefix="/papers/{paper_id}/key")


def show(request, paper, key_type, text, message="", error=""):
    context = {"paper": paper, "key_type": key_type, "text": text,
               "message": message, "error": error}
    return templates.TemplateResponse(request, "key.html", context)


@router.get("")
def key_page(request: Request, type: str = "final", paper=Depends(find_paper),
             db: sqlite3.Connection = Depends(get_db)):
    return show(request, paper, type, repo.as_text(db, paper["id"], type))


@router.post("")
async def save_key(request: Request, paper=Depends(find_paper),
                   db: sqlite3.Connection = Depends(get_db)):
    form = await request.form()
    key_type, text = form.get("type", "final"), form.get("answers", "")
    try:
        count = service.save(db, paper["id"], key_type, text)
    except (ValueError, sqlite3.IntegrityError) as e:
        return show(request, paper, key_type, text, error=str(e))
    return show(request, paper, key_type, text, message=f"Saved {count} answer(s).")