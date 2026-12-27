import uuid

from app import config

MAX_BYTES = 5 * 1024 * 1024
# The first bytes of a file say what it really is
SIGNATURES = {b"\x89PNG\r\n\x1a\n": "png", b"\xff\xd8\xff": "jpg", b"GIF8": "gif"}


def save(data: bytes) -> str:
    """Store an image and return its new file name."""
    if len(data) > MAX_BYTES:
        raise ValueError("Image is larger than 5 MB.")
    ext = next((e for start, e in SIGNATURES.items() if data.startswith(start)), None)
    if data[:4] == b"RIFF" and data[8:12] == b"WEBP":
        ext = "webp"
    if not ext:
        raise ValueError("Use a PNG, JPG, GIF or WEBP image.")
    config.IMAGES_DIR.mkdir(parents=True, exist_ok=True)
    name = f"{uuid.uuid4().hex}.{ext}"
    (config.IMAGES_DIR / name).write_bytes(data)
    return name