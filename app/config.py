"""Paths used across the app. Change them here only."""
import os
from pathlib import Path

APP_DIR = Path(__file__).resolve().parent
ROOT_DIR = APP_DIR.parent
DATA_DIR = Path(os.environ.get("PYQ_DATA_DIR", ROOT_DIR / "data"))
DB_PATH = DATA_DIR / "pyq.db"
MIGRATIONS_DIR = APP_DIR / "db" / "migrations"
TEMPLATES_DIR = APP_DIR / "web" / "templates"
STATIC_DIR = APP_DIR / "web" / "static"
IMAGES_DIR = DATA_DIR / "images"
