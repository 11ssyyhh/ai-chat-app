"""Shared helpers for user-uploaded files stored under data/uploads."""

import os
import re
import uuid
from pathlib import Path


UPLOAD_ROOT = Path(
    os.environ.get("MY_LEGAL_UPLOAD_DIR")
    or (Path(__file__).resolve().parent.parent / "data" / "uploads")
)
MAX_UPLOAD_BYTES = 20 * 1024 * 1024
MAX_IMAGE_BYTES = 10 * 1024 * 1024
ALLOWED_EXTENSIONS = {".jpg", ".jpeg", ".png", ".webp", ".gif", ".pdf", ".docx", ".txt", ".md"}
IMAGE_EXTENSIONS = {".jpg", ".jpeg", ".png", ".webp", ".gif"}


def safe_segment(value: str | None) -> str:
    text = re.sub(r"[^0-9A-Za-z_-]", "", value or "")
    return text[:64] or "unknown"


def upload_disk_path(relative_path: str) -> Path:
    relative_path = str(relative_path or "").replace("\\", "/")
    if relative_path.startswith("data/uploads/"):
        relative_path = relative_path[len("data/uploads/") :]
    candidate = (UPLOAD_ROOT / relative_path).resolve()
    root = UPLOAD_ROOT.resolve()
    if candidate != root and root not in candidate.parents:
        raise ValueError("invalid upload path")
    return candidate


def delete_upload_file(relative_path: str | None) -> None:
    if not relative_path:
        return
    try:
        upload_disk_path(relative_path).unlink(missing_ok=True)
    except ValueError:
        pass


def save_upload(relative_dir: str, original_name: str, content: bytes) -> str:
    original = Path(original_name or "file").name
    extension = Path(original).suffix.lower()
    safe_name = f"{uuid.uuid4().hex}{extension}"
    relative_path = f"{relative_dir}/{safe_name}"
    target = upload_disk_path(relative_path)
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_bytes(content)
    return relative_path
