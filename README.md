# PYQ Manager

## Run on Windows
1. Install Python 3.11 or newer from python.org (keep the "py launcher" option).
2. Double-click `setup.bat` once (needs internet).
3. Double-click `run.bat`, then open http://127.0.0.1:8000

## Layout
- `app/db` connection and migrations
- `app/repositories` all SQL
- `app/services` rules (printed wording, merging, search)
- `app/models` Pydantic shapes
- `app/web` routes, templates, static files
- `app/ingest` OCR, later
- `data` database, PDFs, images (not in Git; back it up yourself)

## Database changes
`001_initial.sql` is frozen. Put every later change in `002_name.sql`, and so on.
