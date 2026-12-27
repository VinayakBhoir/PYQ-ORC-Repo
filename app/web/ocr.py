from fastapi import APIRouter, File, Form, HTTPException, UploadFile

from app.services import ocr

router = APIRouter()


@router.post("/ocr")
def run_ocr(image: UploadFile = File(...), lang: str = Form("en")):
    try:
        raw = ocr.read(image.file.read(), lang)
    except ValueError as e:
        raise HTTPException(400, str(e))
    return {"raw": raw, **ocr.parse(raw)}