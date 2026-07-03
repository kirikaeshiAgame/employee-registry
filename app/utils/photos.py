import uuid
from pathlib import Path

from fastapi import UploadFile

from app.config import settings

ALLOWED_CONTENT_TYPES = {
    "image/jpeg": "jpg",
    "image/png": "png",
    "image/webp": "webp",
}


class PhotoValidationError(Exception):
    pass


def _upload_root() -> Path:
    root = Path(settings.upload_dir)
    root.mkdir(parents=True, exist_ok=True)
    return root


def save_photo(upload: UploadFile) -> str:
    """Validate and persist an uploaded photo, returning its relative static path."""
    if upload.content_type not in ALLOWED_CONTENT_TYPES:
        raise PhotoValidationError(
            "Допустимые форматы фото: JPEG, PNG, WEBP"
        )

    max_bytes = settings.max_photo_size_kb * 1024
    contents = upload.file.read(max_bytes + 1)
    if len(contents) > max_bytes:
        raise PhotoValidationError(
            f"Размер фото превышает {settings.max_photo_size_kb} КБ"
        )
    if not contents:
        raise PhotoValidationError("Файл фото пуст")

    ext = ALLOWED_CONTENT_TYPES[upload.content_type]
    filename = f"{uuid.uuid4().hex}.{ext}"
    dest = _upload_root() / filename
    dest.write_bytes(contents)

    return filename


def delete_photo(photo_path: str | None) -> None:
    if not photo_path:
        return
    filename = Path(photo_path).name
    dest = _upload_root() / filename
    dest.unlink(missing_ok=True)
