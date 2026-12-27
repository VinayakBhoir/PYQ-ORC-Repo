import sqlite3

from fastapi import APIRouter, Depends, File, Form, HTTPException, UploadFile

from app.db.connection import get_db
from app.repositories import classify
from app.services import ai, ocr

router = APIRouter()



@router.post("/ocr")
def run_ocr(
    image: UploadFile = File(...),
    lang: str = Form("en"),
    use_ai: str = Form(""),
    db: sqlite3.Connection = Depends(get_db)
):
    data = image.file.read()

    try:
        raw = ocr.read(data, lang)
    except ValueError as e:
        raise HTTPException(400, str(e))

    if use_ai:
        try:
            topics = [
                row["path"]
                for row in classify.topic_paths(db)
            ]

            picture = data if use_ai == "online" else None

            return {
                "raw": raw,
                **ai.structure(raw, topics, picture)
            }

        except (OSError, ValueError, KeyError, IndexError) as e:
            return {
                "raw": raw,
                **ocr.parse(raw),
                "warning": f"AI failed, used plain OCR ({e})."
            }

    return {
        "raw": raw,
        **ocr.parse(raw)
    }
