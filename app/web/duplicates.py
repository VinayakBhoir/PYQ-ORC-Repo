import sqlite3

from fastapi import APIRouter, Depends, HTTPException, Request
from fastapi.responses import RedirectResponse

from app.db.connection import get_db
from app.services import duplicates as service
from app.web.questions import find_paper
from app.web.routes import templates

router = APIRouter(prefix="/papers/{paper_id}/questions/{number}")


def show(request, db, paper, number, error=""):
    mine, found = service.similar(db, paper["id"], number)
    if mine is None:
        raise HTTPException(404, "Question not found")
    context = {"paper": paper, "number": number, "mine": mine,
               "found": found, "error": error}
    return templates.TemplateResponse(request, "similar.html", context)


@router.get("/similar")
def similar(number: int, request: Request, paper=Depends(find_paper),
            db: sqlite3.Connection = Depends(get_db)):
    return show(request, db, paper, number)


@router.post("/merge")
async def merge(number: int, request: Request, paper=Depends(find_paper),
                db: sqlite3.Connection = Depends(get_db)):
    form = await request.form()
    try:
        service.merge(db, paper["id"], number, int(form["target"]))
    except (ValueError, sqlite3.IntegrityError) as e:
        return show(request, db, paper, number, str(e))
    return RedirectResponse(f"/papers/{paper['id']}/questions", status_code=303)