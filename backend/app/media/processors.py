from __future__ import annotations

from pathlib import Path
from typing import Any


def extract_image_metadata(image_path: Path) -> dict[str, Any]:
    """Read basic image dimensions and EXIF tags safely without executing anything."""
    info: dict[str, Any] = {
        "note": "Metadata can be missing, stripped by platforms, or altered. It does not prove authenticity or manipulation."
    }
    try:
        from PIL import ExifTags, Image

        with Image.open(image_path) as img:
            info["width"] = img.width
            info["height"] = img.height
            info["format"] = img.format
            info["mode"] = img.mode
            exif_raw = img.getexif()
            exif_safe: dict[str, str] = {}
            if exif_raw:
                for tag_id, value in exif_raw.items():
                    tag_name = ExifTags.TAGS.get(tag_id, str(tag_id))
                    if tag_name in {"Make", "Model", "DateTime", "DateTimeOriginal", "Software", "Orientation"}:
                        exif_safe[tag_name] = str(value)[:120]
            info["exif"] = exif_safe
    except Exception as exc:
        info["metadata_error"] = f"Could not parse metadata ({type(exc).__name__})."
    return info


def extract_video_keyframes(
    video_path: Path,
    interval_seconds: float = 3.0,
    max_frames: int = 12,
) -> dict[str, Any]:
    """Extract keyframes using OpenCV if installed."""
    try:
        import cv2
    except ImportError:
        return {
            "available": False,
            "frames": [],
            "detail": "OpenCV is not installed on this server; frame extraction unavailable.",
        }

    cap = cv2.VideoCapture(str(video_path))
    if not cap.isOpened():
        return {
            "available": False,
            "frames": [],
            "detail": "Unable to decode video stream with OpenCV.",
        }

    fps = cap.get(cv2.CAP_PROP_FPS) or 0.0
    total_frames = int(cap.get(cv2.CAP_PROP_FRAME_COUNT) or 0)
    width = int(cap.get(cv2.CAP_PROP_FRAME_WIDTH) or 0)
    height = int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT) or 0)
    duration_sec = round(total_frames / fps, 2) if fps > 0 else None

    step = max(1, int(round(fps * interval_seconds))) if fps > 0 else 30
    extracted: list[dict[str, Any]] = []
    frame_idx = 0

    while len(extracted) < max_frames:
        cap.set(cv2.CAP_PROP_POS_FRAMES, frame_idx)
        ok, _ = cap.read()
        if not ok:
            break
        ts = round(frame_idx / fps, 2) if fps > 0 else None
        extracted.append({"frame_index": frame_idx, "timestamp_sec": ts})
        frame_idx += step
        if total_frames and frame_idx >= total_frames:
            break

    cap.release()
    return {
        "available": True,
        "duration_sec": duration_sec,
        "fps": round(fps, 2) if fps else None,
        "width": width,
        "height": height,
        "frames": extracted,
        "detail": f"Inspected {len(extracted)} keyframes.",
    }
