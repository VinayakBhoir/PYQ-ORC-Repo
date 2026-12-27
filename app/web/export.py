import json
import sqlite3
from datetime import date

from fastapi import APIRouter, Depends, Response

from app.db.connection import get_db
from app.repositories import export

router = APIRouter()


@router.get("/export")
def export_json(db: sqlite3.Connection = Depends(get_db)):
    body = json.dumps(export.everything(db), ensure_ascii=False, indent=2)
    headers = {"Content-Disposition": f'attachment; filename="pyq-{date.today()}.json"'}
    return Response(body, media_type="application/json", headers=headers)