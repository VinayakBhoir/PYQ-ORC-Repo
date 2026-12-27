import os
import re
import shutil
import subprocess
import tempfile
from pathlib import Path

TESSERACT = (os.environ.get("TESSERACT_CMD") or shutil.which("tesseract")
             or r"C:\Program Files\Tesseract-OCR\tesseract.exe")
LANGS = {"en": "eng", "mr": "mar", "hi": "hin"}
OPTION = re.compile(r"[(\[]\s*([1-5१-५])\s*[)\]]")
STATEMENT = re.compile(r"^\s*(\(?[a-eअबकड]\s*[.)]|\(?(i{1,3}|iv|v)\s*[.)])\s", re.I)


def read(data: bytes, lang: str) -> str:
    if lang not in LANGS or len(data) > 5 * 1024 * 1024:
        raise ValueError("Unknown language, or image over 5 MB.")
    with tempfile.TemporaryDirectory() as folder:
        image = Path(folder) / "scan"
        image.write_bytes(data)
        try:
            result = subprocess.run(
                [TESSERACT, str(image), "stdout", "-l", LANGS[lang], "--psm", "6"],
                capture_output=True, timeout=60)
        except FileNotFoundError:
            raise ValueError("Tesseract is not installed, or not found.")
        except subprocess.TimeoutExpired:
            raise ValueError("OCR took too long. Crop a smaller area.")
    if result.returncode:
        raise ValueError(result.stderr.decode("utf-8", "replace")[:300])
    return result.stdout.decode("utf-8", "replace")


def parse(text: str) -> dict:
    """Best guess at question, statements and options. Always proofread."""
    text = re.sub(r"Answer Options\s*:?", "", text, flags=re.I)
    marks = []
    for m in OPTION.finditer(text):
        if int(m.group(1)) == len(marks) + 1:  # int() reads Devanagari digits too
            marks.append(m)
    options = []
    for i, m in enumerate(marks):
        end = marks[i + 1].start() if i + 1 < len(marks) else len(text)
        options.append(" ".join(text[m.end():end].split()))

    head = text[:marks[0].start()] if marks else text
    head = re.sub(r"^\s*\d{1,3}\s*\.\s+", "", head)  # leading question number
    stem, statements, closing = [], [], []
    for line in (x.strip() for x in head.splitlines()):
        if not line:
            continue
        if STATEMENT.match(line):
            statements.append(line)
        else:
            (closing if statements else stem).append(line)
    if len(statements) < 2:
        stem, statements, closing = stem + statements + closing, [], []
    return {"stem": " ".join(stem), "statements": "\n".join(statements),
            "closing": " ".join(closing), "options": options}