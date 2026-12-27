import sqlite3

from fastapi import APIRouter, Depends, HTTPException, Request
from fastapi.responses import RedirectResponse
from pydantic import ValidationError

from app.db.connection import get_db
from app.models.paper import Paper
from app.repositories import papers as repo
from app.services import papers as service
from app.web.routes import templates

router = APIRouter(prefix="/papers")


def show_form(request, values, paper_id=None, errors=()):
    context = {"values": values, "paper_id": paper_id, "errors": errors}
    return templates.TemplateResponse(
        request, "paper_form.html", context, status_code=422 if errors else 200
    )


@router.get("")
def list_papers(request: Request, db: sqlite3.Connection = Depends(get_db)):
    return templates.TemplateResponse(
        request, "papers.html", {"papers": repo.list_all(db)}
    )


@router.get("/new")
def new_paper(request: Request):
    return show_form(request, {})


@router.get("/{paper_id}/edit")
def edit_paper(paper_id: str, request: Request,
               db: sqlite3.Connection = Depends(get_db)):
    paper = repo.get(db, paper_id)
    if not paper:
        raise HTTPException(404, "Paper not found")
    return show_form(request, paper, paper_id)


async def save(request, db, paper_id=None):
    values = dict(await request.form())
    try:
        paper = Paper(**values)
        if paper_id:
            service.update(db, paper_id, paper)
        else:
            service.create(db, paper)
    except ValidationError as e:
        errors = [f"{'.'.join(map(str, x['loc']))}: {x['msg']}" for x in e.errors()]
        return show_form(request, values, paper_id, errors)
    except (ValueError, sqlite3.IntegrityError) as e:
        return show_form(request, values, paper_id, [str(e)])
    return RedirectResponse("/papers", status_code=303)


@router.post("/new")
async def create_paper(request: Request, db: sqlite3.Connection = Depends(get_db)):
    return await save(request, db)


@router.post("/{paper_id}/edit")
async def update_paper(paper_id: str, request: Request,
                       db: sqlite3.Connection = Depends(get_db)):
    if not repo.get(db, paper_id):
        raise HTTPException(404, "Paper not found")
    return await save(request, db, paper_id)