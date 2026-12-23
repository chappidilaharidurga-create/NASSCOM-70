from __future__ import annotations

import hashlib
import re
import uuid
from dataclasses import dataclass
from pathlib import Path

from fastapi import HTTPException, UploadFile, status

from app.core.config import get_settings

ALLOWED_FORMATS: dict[str, dict[str, set[str]]] = {
    "image": {
        "extensions": {".jpg", ".jpeg", ".png", ".webp"},
        "mimes": {"image/jpeg", "image/png", "image/webp"},
    },
    "video": {
        "extensions": {".mp4", ".mov", ".webm"},
        "mimes": {"video/mp4", "video/quicktime", "video/webm"},
    },
    "audio": {
        "extensions": {".mp3", ".wav", ".m4a", ".aac"},
        "mimes": {"audio/mpeg", "audio/wav", "audio/x-wav", "audio/mp4", "audio/x-m4a", "audio/aac"},
    },
}


@dataclass
class ValidatedUpload:
    storage_key: str
    storage_path: Path
    original_filename: str
    content_type: str
    detected_mime: str
    file_size_bytes: int
    sha256_hash: str


def _sanitize_filename(filename: str | None) -> str:
    base = Path(filename or "upload").name
    cleaned = re.sub(r"[^A-Za-z0-9._\- ]+", "_", base).strip()
    return cleaned[:200] or "upload"


def _detect_signature_mime(header: bytes, ext: str) -> str | None:
    if len(header) >= 3 and header[:3] == b"\xff\xd8\xff":
        return "image/jpeg"
    if len(header) >= 8 and header[:8] == b"\x89PNG\r\n\x1a\n":
        return "image/png"
    if len(header) >= 12 and header[:4] == b"RIFF" and header[8:12] == b"WEBP":
        return "image/webp"
    if len(header) >= 12 and header[:4] == b"RIFF" and header[8:12] == b"WAVE":
        return "audio/wav"
    if len(header) >= 4 and header[:4] == b"\x1a\x45\xdf\xa3":
        return "video/webm"
    if len(header) >= 12 and header[4:8] == b"ftyp":
        brand = header[8:12]
        if brand in {b"qt  "}:
            return "video/quicktime"
        if brand in {b"M4A ", b"M4B ", b"M4P "}:
            return "audio/mp4"
        if ext == ".m4a":
            return "audio/mp4"
        if ext == ".mov":
            return "video/quicktime"
        return "video/mp4"
    if len(header) >= 3 and header[:3] == b"ID3":
        return "audio/mpeg"
    if len(header) >= 2 and header[0] == 0xFF and (header[1] & 0xE0) == 0xE0:
        if ext == ".aac":
            return "audio/aac"
        return "audio/mpeg"
    return None


def _max_bytes_for_modality(modality: str) -> int:
    s = get_settings()
    if modality == "image":
        return s.MAX_IMAGE_UPLOAD_MB * 1024 * 1024
    if modality == "audio":
        return s.MAX_AUDIO_UPLOAD_MB * 1024 * 1024
    if modality == "video":
        return s.MAX_VIDEO_UPLOAD_MB * 1024 * 1024
    raise ValueError(f"Unsupported media modality: {modality}")


async def validate_and_store_upload(upload: UploadFile, modality: str) -> ValidatedUpload:
    if modality not in ALLOWED_FORMATS:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Unsupported modality.")

    rules = ALLOWED_FORMATS[modality]
    original_filename = _sanitize_filename(upload.filename)
    ext = Path(original_filename).suffix.lower()
    if ext not in rules["extensions"]:
        allowed = ", ".join(sorted(rules["extensions"]))
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Unsupported file extension '{ext}'. Allowed: {allowed}.",
        )

    max_bytes = _max_bytes_for_modality(modality)
    content = await upload.read(max_bytes + 1)
    if not content:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Uploaded file is empty.",
        )
    if len(content) > max_bytes:
        raise HTTPException(
            status_code=status.HTTP_413_REQUEST_ENTITY_TOO_LARGE,
            detail=f"File exceeds the maximum allowed size of {max_bytes // (1024 * 1024)} MB.",
        )

    detected_mime = _detect_signature_mime(content[:32], ext)
    if not detected_mime or detected_mime not in rules["mimes"]:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="File content signature does not match an allowed media format.",
        )

    sha256_hash = hashlib.sha256(content).hexdigest()
    storage_key = f"{modality}_{uuid.uuid4().hex}{ext}"
    upload_root = get_settings().upload_path
    target_path = (upload_root / storage_key).resolve()
    if upload_root not in target_path.parents:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Invalid storage path.")

    target_path.write_bytes(content)

    return ValidatedUpload(
        storage_key=storage_key,
        storage_path=target_path,
        original_filename=original_filename,
        content_type=upload.content_type or detected_mime,
        detected_mime=detected_mime,
        file_size_bytes=len(content),
        sha256_hash=sha256_hash,
    )


def delete_stored_file(storage_key: str) -> None:
    if not storage_key or "/" in storage_key or "\\" in storage_key or ".." in storage_key:
        return
    upload_root = get_settings().upload_path
    target_path = (upload_root / storage_key).resolve()
    if upload_root in target_path.parents and target_path.is_file():
        try:
            target_path.unlink()
        except OSError:
            pass
