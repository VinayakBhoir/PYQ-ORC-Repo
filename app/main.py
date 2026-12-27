from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.staticfiles import StaticFiles

from app import config
from app.db.connection import connect
from app.db.migrate import migrate
from app.web.papers import router as papers_router
from app.web.questions import router as questions_router
from app.web.routes import router
from app.web.search import router as search_router
from app.web.keys import router as keys_router
from app.web.duplicates import router as duplicates_router
from app.web.ocr import router as ocr_router
from app.web.export import router as export_router


@asynccontextmanager
async def lifespan(app: FastAPI):
    conn = connect()
    try:
        migrate(conn)
    finally:
        conn.close()
    yield


app = FastAPI(title="PYQ Manager", lifespan=lifespan)
config.IMAGES_DIR.mkdir(parents=True, exist_ok=True)
app.mount("/static", StaticFiles(directory=config.STATIC_DIR), name="static")
app.mount("/images", StaticFiles(directory=config.IMAGES_DIR), name="images")
app.include_router(router)
app.include_router(papers_router)
app.include_router(questions_router)
app.include_router(search_router)
app.include_router(keys_router)
app.include_router(duplicates_router)
app.include_router(ocr_router)
app.include_router(export_router)