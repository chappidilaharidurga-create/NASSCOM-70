from __future__ import annotations

import re

_TELUGU_RE = re.compile(r"[\u0C00-\u0C7F]")
_DEVANAGARI_RE = re.compile(r"[\u0900-\u097F]")
_LATIN_RE = re.compile(r"[A-Za-z]")


def detect_script_language(text: str, requested: str = "auto") -> str:
    """Lightweight Unicode script heuristic for English, Hindi, and Telugu."""
    if requested in {"en", "te", "hi"}:
        return requested
    if not text:
        return "unknown"
    te_count = len(_TELUGU_RE.findall(text))
    hi_count = len(_DEVANAGARI_RE.findall(text))
    en_count = len(_LATIN_RE.findall(text))
    counts = [("te", te_count), ("hi", hi_count), ("en", en_count)]
    counts.sort(key=lambda pair: pair[1], reverse=True)
    if counts[0][1] == 0:
        return "unknown"
    return counts[0][0]
