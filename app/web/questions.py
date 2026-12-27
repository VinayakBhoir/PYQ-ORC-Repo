import sqlite3

from fastapi import APIRouter, Depends, HTTPException, Request
from fastapi.responses import RedirectResponse
from pydantic import ValidationError
from starlette.datastructures import UploadFile

from app.db.connection import get_db
from app.models.question import FORMATS, LANGUAGES, MAX_OPTIONS, SLOTS, QuestionEntry
from app.repositories import papers as paper_repo
from app.repositories import questions as repo
from app.services import images
from app.services import questions as service
from app.web.routes import templates
from app.repositories import classify

router = APIRouter(prefix="/papers/{paper_id}/questions")


def find_paper(paper_id: str, db: sqlite3.Connection = Depends(get_db)) -> dict:
    paper = paper_repo.get(db, paper_id)
    if not paper:
        raise HTTPException(404, "Paper not found")
    return paper


def show_form(request, paper, values, number=None, errors=(), saved=None):
    context = {"paper": paper, "values": values, "number": number, "errors": errors,
               "saved": saved, "languages": LANGUAGES, "formats": FORMATS,
               "max_options": MAX_OPTIONS}
    return templates.TemplateResponse(
        request, "question_form.html", context, status_code=422 if errors else 200)


@router.get("")
def list_questions(request: Request, paper=Depends(find_paper),
                   db: sqlite3.Connection = Depends(get_db)):
    context = {"paper": paper, "questions": repo.list_for_paper(db, paper["id"])}
    return templates.TemplateResponse(request, "questions.html", context)


@router.get("/new")
def new_question(request: Request, page: str = "", saved: int | None = None,
                 paper=Depends(find_paper), db: sqlite3.Connection = Depends(get_db)):
    values = {"number": repo.next_number(db, paper["id"]), "page": page,
              "format": "direct", "status": "draft"}
    return show_form(request, paper, values, saved=saved)


@router.get("/{number}/edit")
def edit_question(number: int, request: Request, paper=Depends(find_paper),
                  db: sqlite3.Connection = Depends(get_db)):
    row = repo.get(db, paper["id"], number)
    if not row or row["format"] not in FORMATS:
        raise HTTPException(404, "Question not found or not editable yet")
    values = service.to_form(row, repo.answers(db, row["question_id"]))
    values.update(classify.load(db, row["question_id"]))
    values["shared"] = repo.times_used(db, row["question_id"])
    values["own_wording"] = "1" if row["printed"] else ""
    return show_form(request, paper, values, number)


async def submit(request, paper, db, number=None):
    form = await request.form()
    values = {k: v for k, v in form.items() if not isinstance(v, UploadFile)}
    values["correct"] = form.getlist("correct")
    values["printed"] = form.getlist("printed")
    try:
        # Store new images first, so they survive if another field has an error
        for slot in SLOTS:
            upload = form.get(f"file_{slot}")
            if isinstance(upload, UploadFile) and upload.filename:
                values[f"img_{slot}"] = images.save(await upload.read())
            elif values.get(f"remove_{slot}"):
                values.pop(f"img_{slot}", None)
        entry = QuestionEntry.model_validate(values)
        service.save(db, paper["id"], entry, number)
    except ValidationError as e:
        errors = [f"{'.'.join(map(str, x['loc']))} {x['msg']}".removeprefix(" Value error, ")
                  for x in e.errors()]
        return show_form(request, paper, values, number, errors)
    except (ValueError, sqlite3.IntegrityError) as e:
        return show_form(request, paper, values, number, [str(e)])
    base = f"/papers/{paper['id']}/questions"
    if number is None:  # keep entering: open the next blank question
        url = f"{base}/new?saved={entry.number}&page={entry.page or ''}"
    else:
        url = base
    return RedirectResponse(url, status_code=303)

@router.post("/new")
async def create_question(request: Request, paper=Depends(find_paper),
                          db: sqlite3.Connection = Depends(get_db)):
    return await submit(request, paper, db)


@router.post("/{number}/edit")
async def update_question(number: int, request: Request, paper=Depends(find_paper),
                          db: sqlite3.Connection = Depends(get_db)):
    if not repo.get(db, paper["id"], number):
        raise HTTPException(404, "Question not found")
    return await submit(request, paper, db, number)