import sqlite3

from fastapi import APIRouter, Depends, Request

from app.db.connection import get_db
from app.models.question import FORMATS
from app.repositories import classify, search
from app.web.routes import templates

router = APIRouter()


@router.get("/search")
def search_page(request: Request, db: sqlite3.Connection = Depends(get_db)):
    f = dict(request.query_params)
    context = {"f": f, "results": search.find(db, f), "formats": FORMATS,
               "topics": classify.topic_paths(db), **search.choices(db)}
    return templates.TemplateResponse(request, "search.html", context)