import sqlite3

from fastapi import APIRouter, Depends, Request
from fastapi.templating import Jinja2Templates

from app import config
from app.db.connection import get_db
from app.repositories import stats

router = APIRouter()
templates = Jinja2Templates(directory=config.TEMPLATES_DIR)


@router.get("/")
def home(request: Request, db: sqlite3.Connection = Depends(get_db)):
    context = {
        "counts": stats.counts(db),
        "schema_version": db.execute("PRAGMA user_version").fetchone()[0],
        "sqlite_version": sqlite3.sqlite_version,
    }
    return templates.TemplateResponse(request, "home.html", context)
