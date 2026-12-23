from __future__ import annotations

import base64
import json
import mimetypes
import re
import time
from pathlib import Path
from typing import Any
from urllib.parse import urlparse

import httpx

from app.ai.interfaces import (
    ClaimExtractor,
    EvidenceCandidate,
    EvidenceSearchProvider,
    EvidenceSummarizer,
    OCRProvider,
    ProviderResult,
    ReverseImageSearchProvider,
    SpeechToTextProvider,
    SyntheticMediaDetector,
    TextClassifier,
    VisionAnalyzer,
)
from app.core.config import get_settings

PRIMARY_DOMAIN_HINTS = (
    ".gov",
    ".gov.in",
    ".edu",
    ".ac.in",
    "who.int",
    "un.org",
    "cdc.gov",
    "nih.gov",
    "nature.com",
    "science.org",
    "reuters.com",
    "apnews.com",
)
FACT_CHECK_HINTS = (
    "factcheck.org",
    "snopes.com",
    "politifact.com",
    "altnews.in",
    "boomlive.in",
    "pib.gov.in",
    "fullfact.org",
    "afp.com",
)


def classify_source_type(url: str) -> str:
    host = (urlparse(url).hostname or "").lower()
    if any(hint in host for hint in FACT_CHECK_HINTS):
        return "FACT_CHECK"
    if any(hint in host for hint in PRIMARY_DOMAIN_HINTS):
        return "PRIMARY"
    return "SECONDARY"


def infer_stance_from_rating(rating: str | None) -> str:
    if not rating:
        return "NEUTRAL"
    r = rating.lower()
    if any(k in r for k in ("false", "fake", "misleading", "hoax", "altered", "incorrect", "pants on fire", "fabricated")):
        return "CONTRADICTING"
    if any(k in r for k in ("mixed", "partly", "partially", "half true", "missing context", "needs context")):
        return "QUALIFYING"
    if any(k in r for k in ("true", "accurate", "correct", "verified", "confirmed")):
        return "SUPPORTING"
    return "NEUTRAL"


# ------------------------------------------------------------------------------
# Claim Extractors
# ------------------------------------------------------------------------------

class HeuristicClaimExtractor(ClaimExtractor):
    """Deterministic sentence-splitting claim extractor when no LLM is configured."""

    name = "deterministic_sentence_extractor"

    _OPINION_MARKERS = re.compile(
        r"\b(i think|i believe|in my opinion|should|must|best|worst|terrible|amazing|feel like)\b",
        re.IGNORECASE,
    )

    async def extract_claims(self, text: str, language: str = "auto") -> ProviderResult:
        t0 = time.monotonic()
        cleaned = re.sub(r"\s+", " ", text).strip()
        # Split on Latin and Indic sentence delimiters (., !, ?, ।)
        raw_parts = re.split(r"(?<=[.!?।])\s+|\n+", cleaned)
        claims: list[dict[str, Any]] = []
        for part in raw_parts:
            candidate = part.strip(" \t\r\n-•*")
            if len(candidate) < 12:
                continue
            verifiability = "OPINION" if self._OPINION_MARKERS.search(candidate) else "FACTUAL"
            claims.append(
                {
                    "original_text": candidate,
                    "normalized_text": candidate,
                    "language": language if language != "auto" else None,
                    "verifiability": verifiability,
                }
            )
            if len(claims) >= 12:
                break

        if not claims and len(cleaned) >= 5:
            claims.append(
                {
                    "original_text": cleaned[:500],
                    "normalized_text": cleaned[:500],
                    "language": language if language != "auto" else None,
                    "verifiability": "FACTUAL",
                }
            )

        return ProviderResult(
            status="COMPLETED",
            provider_name=self.name,
            data={"claims": claims},
            detail="Extracted using deterministic sentence segmentation (LLM provider not configured).",
            duration_ms=int((time.monotonic() - t0) * 1000),
            version="1.0",
        )


class OpenAICompatibleClaimExtractor(ClaimExtractor):
    def __init__(self, api_key: str, base_url: str, model: str) -> None:
        self.api_key = api_key
        self.base_url = base_url.rstrip("/")
        self.model = model
        self.name = f"openai_compatible:{model}"

    async def extract_claims(self, text: str, language: str = "auto") -> ProviderResult:
        t0 = time.monotonic()
        prompt = (
            "Extract up to 10 atomic, checkable factual claims from the text below. "
            "Do NOT invent facts or alter meaning. Return strict JSON: "
            '{"claims": [{"original_text": "...", "normalized_text": "...", "verifiability": "FACTUAL|OPINION|UNVERIFIABLE"}]}. '
            f"Requested language hint: {language}.\n\nTEXT:\n{text[:8000]}"
        )
        try:
            async with httpx.AsyncClient(timeout=25.0) as client:
                resp = await client.post(
                    f"{self.base_url}/chat/completions",
                    headers={"Authorization": f"Bearer {self.api_key}"},
                    json={
                        "model": self.model,
                        "temperature": 0.0,
                        "response_format": {"type": "json_object"},
                        "messages": [
                            {"role": "system", "content": "You are a precise claim extraction assistant. Output valid JSON only."},
                            {"role": "user", "content": prompt},
                        ],
                    },
                )
                resp.raise_for_status()
                content = resp.json()["choices"][0]["message"]["content"]
                parsed = json.loads(content)
                claims = parsed.get("claims", [])
                return ProviderResult(
                    status="COMPLETED",
                    provider_name=self.name,
                    data={"claims": claims[:10]},
                    detail="Extracted atomic claims via configured LLM.",
                    duration_ms=int((time.monotonic() - t0) * 1000),
                    version=self.model,
                )
        except Exception as exc:
            return ProviderResult(
                status="FAILED",
                provider_name=self.name,
                detail=f"LLM claim extraction failed ({type(exc).__name__}).",
                duration_ms=int((time.monotonic() - t0) * 1000),
            )


# ------------------------------------------------------------------------------
# Evidence Search Providers
# ------------------------------------------------------------------------------

class UnavailableEvidenceSearchProvider(EvidenceSearchProvider):
    name = "none"

    async def search(self, query: str, language: str = "auto") -> ProviderResult:
        return ProviderResult(
            status="UNAVAILABLE",
            provider_name=self.name,
            data={"candidates": []},
            detail=(
                "No evidence search or fact-check provider is configured "
                "(set SEARCH_PROVIDER and API key in backend/.env)."
            ),
        )


class GoogleFactCheckProvider(EvidenceSearchProvider):
    name = "google_factcheck"

    def __init__(self, api_key: str) -> None:
        self.api_key = api_key

    async def search(self, query: str, language: str = "auto") -> ProviderResult:
        t0 = time.monotonic()
        params: dict[str, str] = {"query": query[:300], "key": self.api_key, "pageSize": "5"}
        if language in {"en", "hi", "te"}:
            params["languageCode"] = language
        try:
            async with httpx.AsyncClient(timeout=15.0) as client:
                resp = await client.get(
                    "https://factchecktools.googleapis.com/v1alpha1/claims:search",
                    params=params,
                )
                resp.raise_for_status()
                raw_claims = resp.json().get("claims", [])
                candidates: list[EvidenceCandidate] = []
                for item in raw_claims:
                    for review in item.get("claimReview", [])[:2]:
                        url = review.get("url", "")
                        if not url.startswith(("http://", "https://")):
                            continue
                        publisher = (review.get("publisher") or {}).get("name")
                        rating = review.get("textualRating")
                        title = review.get("title") or item.get("text") or "Fact-Check Review"
                        excerpt = f"Reviewed claim: {item.get('text', '')} — Rating: {rating or 'Not specified'}."
                        candidates.append(
                            EvidenceCandidate(
                                title=title[:480],
                                url=url,
                                publisher=publisher,
                                published_at=review.get("reviewDate"),
                                excerpt=excerpt,
                                source_type="FACT_CHECK",
                                stance=infer_stance_from_rating(rating),
                                provider_name=self.name,
                                credibility_notes="Retrieved from Google Fact Check Tools API.",
                            )
                        )
                return ProviderResult(
                    status="COMPLETED",
                    provider_name=self.name,
                    data={"candidates": candidates},
                    detail=f"Retrieved {len(candidates)} fact-check reviews.",
                    duration_ms=int((time.monotonic() - t0) * 1000),
                )
        except Exception as exc:
            return ProviderResult(
                status="FAILED",
                provider_name=self.name,
                data={"candidates": []},
                detail=f"Google Fact Check API request failed ({type(exc).__name__}).",
                duration_ms=int((time.monotonic() - t0) * 1000),
            )


class TavilySearchProvider(EvidenceSearchProvider):
    name = "tavily"

    def __init__(self, api_key: str) -> None:
        self.api_key = api_key

    async def search(self, query: str, language: str = "auto") -> ProviderResult:
        t0 = time.monotonic()
        try:
            async with httpx.AsyncClient(timeout=18.0) as client:
                resp = await client.post(
                    "https://api.tavily.com/search",
                    json={
                        "api_key": self.api_key,
                        "query": query[:300],
                        "search_depth": "advanced",
                        "max_results": 5,
                        "include_answer": False,
                    },
                )
                resp.raise_for_status()
                results = resp.json().get("results", [])
                candidates: list[EvidenceCandidate] = []
                for item in results:
                    url = item.get("url", "")
                    if not url.startswith(("http://", "https://")):
                        continue
                    publisher = urlparse(url).hostname
                    candidates.append(
                        EvidenceCandidate(
                            title=(item.get("title") or publisher or "Web Source")[:480],
                            url=url,
                            publisher=publisher,
                            published_at=item.get("published_date"),
                            excerpt=(item.get("content") or "")[:900],
                            source_type=classify_source_type(url),
                            stance="NEUTRAL",
                            provider_name=self.name,
                            credibility_notes="Retrieved from Tavily Search; stance requires evidence evaluation.",
                        )
                    )
                return ProviderResult(
                    status="COMPLETED",
                    provider_name=self.name,
                    data={"candidates": candidates},
                    detail=f"Retrieved {len(candidates)} web sources.",
                    duration_ms=int((time.monotonic() - t0) * 1000),
                )
        except Exception as exc:
            return ProviderResult(
                status="FAILED",
                provider_name=self.name,
                data={"candidates": []},
                detail=f"Tavily search failed ({type(exc).__name__}).",
                duration_ms=int((time.monotonic() - t0) * 1000),
            )


class SerperSearchProvider(EvidenceSearchProvider):
    name = "serper"

    def __init__(self, api_key: str) -> None:
        self.api_key = api_key

    async def search(self, query: str, language: str = "auto") -> ProviderResult:
        t0 = time.monotonic()
        try:
            async with httpx.AsyncClient(timeout=18.0) as client:
                resp = await client.post(
                    "https://google.serper.dev/search",
                    headers={"X-API-KEY": self.api_key, "Content-Type": "application/json"},
                    json={"q": query[:300], "num": 5},
                )
                resp.raise_for_status()
                results = resp.json().get("organic", [])
                candidates: list[EvidenceCandidate] = []
                for item in results:
                    url = item.get("link", "")
                    if not url.startswith(("http://", "https://")):
                        continue
                    publisher = urlparse(url).hostname
                    candidates.append(
                        EvidenceCandidate(
                            title=(item.get("title") or publisher or "Web Source")[:480],
                            url=url,
                            publisher=publisher,
                            published_at=item.get("date"),
                            excerpt=(item.get("snippet") or "")[:900],
                            source_type=classify_source_type(url),
                            stance="NEUTRAL",
                            provider_name=self.name,
                            credibility_notes="Retrieved from Serper Search; stance requires evidence evaluation.",
                        )
                    )
                return ProviderResult(
                    status="COMPLETED",
                    provider_name=self.name,
                    data={"candidates": candidates},
                    detail=f"Retrieved {len(candidates)} web sources.",
                    duration_ms=int((time.monotonic() - t0) * 1000),
                )
        except Exception as exc:
            return ProviderResult(
                status="FAILED",
                provider_name=self.name,
                data={"candidates": []},
                detail=f"Serper search failed ({type(exc).__name__}).",
                duration_ms=int((time.monotonic() - t0) * 1000),
            )


# ------------------------------------------------------------------------------
# Optional Tone / Sentiment Classifier
# ------------------------------------------------------------------------------

class UnavailableTextClassifier(TextClassifier):
    name = "none"

    async def classify_tone(self, text: str, language: str = "auto") -> ProviderResult:
        return ProviderResult(
            status="UNAVAILABLE",
            provider_name=self.name,
            detail="Tone/sentiment classifier is not configured. Note: sentiment is never used as a truth signal.",
        )


# ------------------------------------------------------------------------------
# OCR Provider (Tesseract)
# ------------------------------------------------------------------------------

class TesseractOCRProvider(OCRProvider):
    name = "tesseract"

    def extract_text(self, image_path: str, language: str = "auto") -> ProviderResult:
        t0 = time.monotonic()
        settings = get_settings()
        try:
            import pytesseract
            from PIL import Image
        except ImportError:
            return ProviderResult(
                status="UNAVAILABLE",
                provider_name=self.name,
                detail="pytesseract or Pillow is not installed.",
            )

        if settings.TESSERACT_CMD:
            pytesseract.pytesseract.tesseract_cmd = settings.TESSERACT_CMD

        lang_map = {"en": "eng", "hi": "hin", "te": "tel", "auto": "eng"}
        tess_lang = lang_map.get(language, "eng")
        try:
            with Image.open(image_path) as img:
                text = pytesseract.image_to_string(img, lang=tess_lang).strip()
            version = str(pytesseract.get_tesseract_version())
            return ProviderResult(
                status="COMPLETED",
                provider_name=self.name,
                data={"text": text, "language": tess_lang},
                detail="OCR completed." if text else "OCR completed; no readable text detected.",
                version=version,
                duration_ms=int((time.monotonic() - t0) * 1000),
            )
        except Exception as exc:
            err_name = type(exc).__name__
            status_val = "UNAVAILABLE" if "TesseractNotFound" in err_name else "FAILED"
            return ProviderResult(
                status=status_val,  # type: ignore[arg-type]
                provider_name=self.name,
                detail=f"Tesseract OCR unavailable or failed ({err_name}).",
                duration_ms=int((time.monotonic() - t0) * 1000),
            )


class UnavailableOCRProvider(OCRProvider):
    name = "none"

    def extract_text(self, image_path: str, language: str = "auto") -> ProviderResult:
        return ProviderResult(
            status="UNAVAILABLE",
            provider_name=self.name,
            detail="OCR provider is disabled by configuration.",
        )


# ------------------------------------------------------------------------------
# Vision Analyzer
# ------------------------------------------------------------------------------

class UnavailableVisionAnalyzer(VisionAnalyzer):
    name = "none"

    async def analyze_image(self, image_path: str, caption: str | None = None) -> ProviderResult:
        return ProviderResult(
            status="UNAVAILABLE",
            provider_name=self.name,
            detail="Vision analysis model is not configured (set VISION_PROVIDER and API key).",
        )


class OpenAICompatibleVisionAnalyzer(VisionAnalyzer):
    def __init__(self, api_key: str, base_url: str, model: str) -> None:
        self.api_key = api_key
        self.base_url = base_url.rstrip("/")
        self.model = model
        self.name = f"vision:{model}"

    async def analyze_image(self, image_path: str, caption: str | None = None) -> ProviderResult:
        t0 = time.monotonic()
        try:
            mime, _ = mimetypes.guess_type(image_path)
            mime = mime or "image/jpeg"
            raw = Path(image_path).read_bytes()
            b64 = base64.b64encode(raw).decode("ascii")
            prompt = (
                "Describe objectively what is visible in this image. Do NOT claim the image is fake or authentic. "
                "List any visible claims, text, or context clues as neutral observations."
            )
            if caption:
                prompt += f"\nCompare objectively with this user-supplied caption/context: {caption[:800]}"

            async with httpx.AsyncClient(timeout=30.0) as client:
                resp = await client.post(
                    f"{self.base_url}/chat/completions",
                    headers={"Authorization": f"Bearer {self.api_key}"},
                    json={
                        "model": self.model,
                        "temperature": 0.0,
                        "messages": [
                            {
                                "role": "user",
                                "content": [
                                    {"type": "text", "text": prompt},
                                    {"type": "image_url", "image_url": {"url": f"data:{mime};base64,{b64}"}},
                                ],
                            }
                        ],
                    },
                )
                resp.raise_for_status()
                observation = resp.json()["choices"][0]["message"]["content"]
                return ProviderResult(
                    status="COMPLETED",
                    provider_name=self.name,
                    data={"observations": observation},
                    detail="Visual content observations generated by configured vision provider.",
                    version=self.model,
                    duration_ms=int((time.monotonic() - t0) * 1000),
                )
        except Exception as exc:
            return ProviderResult(
                status="FAILED",
                provider_name=self.name,
                detail=f"Vision provider failed ({type(exc).__name__}).",
                duration_ms=int((time.monotonic() - t0) * 1000),
            )


# ------------------------------------------------------------------------------
# Speech-to-Text
# ------------------------------------------------------------------------------

class UnavailableSpeechToTextProvider(SpeechToTextProvider):
    name = "none"

    async def transcribe(self, audio_path: str, language: str = "auto") -> ProviderResult:
        return ProviderResult(
            status="UNAVAILABLE",
            provider_name=self.name,
            detail="Speech-to-text provider is not configured (set STT_PROVIDER in backend/.env).",
        )


class OpenAIWhisperProvider(SpeechToTextProvider):
    def __init__(self, api_key: str, base_url: str, model: str) -> None:
        self.api_key = api_key
        self.base_url = base_url.rstrip("/")
        self.model = model
        self.name = f"openai_whisper:{model}"

    async def transcribe(self, audio_path: str, language: str = "auto") -> ProviderResult:
        t0 = time.monotonic()
        try:
            data: dict[str, str] = {"model": self.model, "response_format": "verbose_json"}
            if language in {"en", "hi", "te"}:
                data["language"] = language
            async with httpx.AsyncClient(timeout=90.0) as client:
                with open(audio_path, "rb") as fh:
                    files = {"file": (Path(audio_path).name, fh, "application/octet-stream")}
                    resp = await client.post(
                        f"{self.base_url}/audio/transcriptions",
                        headers={"Authorization": f"Bearer {self.api_key}"},
                        data=data,
                        files=files,
                    )
                resp.raise_for_status()
                payload = resp.json()
                segments = [
                    {
                        "start": seg.get("start"),
                        "end": seg.get("end"),
                        "text": seg.get("text", "").strip(),
                    }
                    for seg in payload.get("segments", [])
                ]
                return ProviderResult(
                    status="COMPLETED",
                    provider_name=self.name,
                    data={
                        "transcript": payload.get("text", "").strip(),
                        "language": payload.get("language"),
                        "segments": segments,
                    },
                    detail="Audio transcribed with Whisper-compatible API.",
                    version=self.model,
                    duration_ms=int((time.monotonic() - t0) * 1000),
                )
        except Exception as exc:
            return ProviderResult(
                status="FAILED",
                provider_name=self.name,
                detail=f"Whisper transcription failed ({type(exc).__name__}).",
                duration_ms=int((time.monotonic() - t0) * 1000),
            )


# ------------------------------------------------------------------------------
# Optional Synthetic Media & Reverse Image Search
# ------------------------------------------------------------------------------

class UnavailableSyntheticMediaDetector(SyntheticMediaDetector):
    name = "none"
    version = "n/a"

    async def analyze(self, file_path: str, modality: str) -> ProviderResult:
        return ProviderResult(
            status="UNAVAILABLE",
            provider_name=self.name,
            detail=(
                "No synthetic-media / deepfake indicator detector is configured. "
                "Indicators are never fabricated or inferred from metadata alone."
            ),
        )


class UnavailableReverseImageSearchProvider(ReverseImageSearchProvider):
    name = "none"

    async def search(self, image_path: str) -> ProviderResult:
        return ProviderResult(
            status="UNAVAILABLE",
            provider_name=self.name,
            detail="No reverse image search provider is configured.",
        )


# ------------------------------------------------------------------------------
# Evidence Summarizer / Stance Evaluator
# ------------------------------------------------------------------------------

class DeterministicEvidenceSummarizer(EvidenceSummarizer):
    name = "deterministic_evidence_policy"

    async def evaluate_claim(
        self,
        claim_text: str,
        evidence: list[EvidenceCandidate],
        language: str = "auto",
    ) -> ProviderResult:
        # Does not fabricate stance; preserves provider-supplied stances strictly.
        return ProviderResult(
            status="COMPLETED",
            provider_name=self.name,
            data={"evidence": evidence, "model_confidence": None},
            detail="Evaluated deterministically using source stances and verdict policy (LLM summarizer not configured).",
            version="1.0",
        )


class OpenAICompatibleEvidenceSummarizer(EvidenceSummarizer):
    def __init__(self, api_key: str, base_url: str, model: str) -> None:
        self.api_key = api_key
        self.base_url = base_url.rstrip("/")
        self.model = model
        self.name = f"llm_evidence_eval:{model}"

    async def evaluate_claim(
        self,
        claim_text: str,
        evidence: list[EvidenceCandidate],
        language: str = "auto",
    ) -> ProviderResult:
        t0 = time.monotonic()
        if not evidence:
            return ProviderResult(
                status="SKIPPED",
                provider_name=self.name,
                data={"evidence": [], "model_confidence": None},
                detail="Skipped LLM evaluation because no external evidence was retrieved.",
            )
        evidence_payload = [
            {"index": i, "title": e.title, "url": e.url, "source_type": e.source_type, "excerpt": e.excerpt[:500]}
            for i, e in enumerate(evidence)
        ]
        prompt = (
            "Evaluate the stance of EACH retrieved evidence excerpt with respect to the claim. "
            "Use ONLY the provided excerpts. Do NOT invent citations or external facts. "
            'Return strict JSON: {"stances": [{"index": 0, "stance": "SUPPORTING|CONTRADICTING|QUALIFYING|NEUTRAL"}]}.\n\n'
            f"CLAIM: {claim_text}\n\nEVIDENCE:\n{json.dumps(evidence_payload, ensure_ascii=False)}"
        )
        try:
            async with httpx.AsyncClient(timeout=25.0) as client:
                resp = await client.post(
                    f"{self.base_url}/chat/completions",
                    headers={"Authorization": f"Bearer {self.api_key}"},
                    json={
                        "model": self.model,
                        "temperature": 0.0,
                        "response_format": {"type": "json_object"},
                        "messages": [
                            {"role": "system", "content": "You are a strict evidence-grounded stance evaluator. Output JSON only."},
                            {"role": "user", "content": prompt},
                        ],
                    },
                )
                resp.raise_for_status()
                content = resp.json()["choices"][0]["message"]["content"]
                parsed = json.loads(content)
                allowed_stances = {"SUPPORTING", "CONTRADICTING", "QUALIFYING", "NEUTRAL"}
                for item in parsed.get("stances", []):
                    idx = item.get("index")
                    stance = item.get("stance", "NEUTRAL")
                    if isinstance(idx, int) and 0 <= idx < len(evidence) and stance in allowed_stances:
                        evidence[idx].stance = stance
            return ProviderResult(
                status="COMPLETED",
                provider_name=self.name,
                data={"evidence": evidence, "model_confidence": None},
                detail="Evidence stance evaluated strictly against retrieved excerpts.",
                version=self.model,
                duration_ms=int((time.monotonic() - t0) * 1000),
            )
        except Exception as exc:
            return ProviderResult(
                status="FAILED",
                provider_name=self.name,
                data={"evidence": evidence, "model_confidence": None},
                detail=f"LLM evidence evaluation failed ({type(exc).__name__}); falling back to deterministic policy.",
                duration_ms=int((time.monotonic() - t0) * 1000),
            )
