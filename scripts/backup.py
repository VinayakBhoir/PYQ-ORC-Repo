"""Run: python -m scripts.backup"""
import sqlite3
import zipfile
from datetime import datetime

from app import config


def main():
    folder = config.ROOT_DIR / "backups"
    folder.mkdir(exist_ok=True)
    stamp = datetime.now().strftime("%Y%m%d-%H%M%S")
    copy = folder / "pyq-copy.db"

    source, target = sqlite3.connect(config.DB_PATH), sqlite3.connect(copy)
    source.backup(target)  # safe even while the app is running
    source.close()
    target.close()

    out = folder / f"pyq-{stamp}.zip"
    with zipfile.ZipFile(out, "w", zipfile.ZIP_DEFLATED) as z:
        z.write(copy, "pyq.db")
        for file in config.DATA_DIR.rglob("*"):
            if file.is_file() and not file.name.startswith("pyq.db"):
                z.write(file, file.relative_to(config.DATA_DIR))
    copy.unlink()
    print(f"Backup saved: {out}")


if __name__ == "__main__":
    main()