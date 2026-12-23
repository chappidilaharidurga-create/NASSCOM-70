from __future__ import annotations

from typing import Any

from app.ai.adapters import (
    DeterministicEvidenceSummarizer,
    GoogleFactCheckProvider,
    HeuristicClaimExtractor,
    OpenAICompatibleClaimExtractor,
    OpenAICompatibleEvidenceSummarizer,
    OpenAICompatibleVisionAnalyzer,
    OpenAIWhisperProvider,
    SerperSearchProvider,
    TavilySearchProvider,
    TesseractOCRProvider,
    UnavailableEvidenceSearchProvider,
    UnavailableOCRProvider,
    UnavailableReverseImageSearchProvider,
    UnavailableSpeechToTextProvider,
    UnavailableSyntheticMediaDetector,
    UnavailableTextClassifier,
    UnavailableVisionAnalyzer,
)
from app.ai.interfaces import (
    ClaimExtractor,
    EvidenceSearchProvider,
    EvidenceSummarizer,
    OCRProvider,
    ReverseImageSearchProvider,
    SpeechToTextProvider,
    SyntheticMediaDetector,
    TextClassifier,
    VisionAnalyzer,
)
from app.core.config import get_settings


def get_claim_extractor() -> ClaimExtractor:
    s = get_settings()
    if s.LLM_PROVIDER in {"openai", "openai_compatible"} and s.LLM_API_KEY:
        return OpenAICompatibleClaimExtractor(s.LLM_API_KEY, s.LLM_BASE_URL, s.LLM_MODEL)
    return HeuristicClaimExtractor()


def get_evidence_search_provider() -> EvidenceSearchProvider:
    s = get_settings()
    if s.SEARCH_PROVIDER == "google_factcheck" and s.GOOGLE_FACTCHECK_API_KEY:
        return GoogleFactCheckProvider(s.GOOGLE_FACTCHECK_API_KEY)
    if s.SEARCH_PROVIDER == "tavily" and s.SEARCH_API_KEY:
        return TavilySearchProvider(s.SEARCH_API_KEY)
    if s.SEARCH_PROVIDER == "serper" and s.SEARCH_API_KEY:
        return SerperSearchProvider(s.SEARCH_API_KEY)
    return UnavailableEvidenceSearchProvider()


def get_text_classifier() -> TextClassifier:
    return UnavailableTextClassifier()


def get_ocr_provider() -> OCRProvider:
    s = get_settings()
    if s.OCR_PROVIDER == "none":
        return UnavailableOCRProvider()
    return TesseractOCRProvider()


def get_vision_analyzer() -> VisionAnalyzer:
    s = get_settings()
    if s.VISION_PROVIDER in {"openai", "openai_compatible"} and s.VISION_API_KEY:
        return OpenAICompatibleVisionAnalyzer(s.VISION_API_KEY, s.VISION_BASE_URL, s.VISION_MODEL)
    return UnavailableVisionAnalyzer()


def get_stt_provider() -> SpeechToTextProvider:
    s = get_settings()
    if s.STT_PROVIDER == "openai_whisper" and s.STT_API_KEY:
        return OpenAIWhisperProvider(s.STT_API_KEY, s.STT_BASE_URL, s.STT_MODEL)
    return UnavailableSpeechToTextProvider()


def get_synthetic_media_detector() -> SyntheticMediaDetector:
    return UnavailableSyntheticMediaDetector()


def get_reverse_image_search_provider() -> ReverseImageSearchProvider:
    return UnavailableReverseImageSearchProvider()


def get_evidence_summarizer() -> EvidenceSummarizer:
    s = get_settings()
    if s.LLM_PROVIDER in {"openai", "openai_compatible"} and s.LLM_API_KEY:
        return OpenAICompatibleEvidenceSummarizer(s.LLM_API_KEY, s.LLM_BASE_URL, s.LLM_MODEL)
    return DeterministicEvidenceSummarizer()


def get_provider_health_summary() -> list[dict[str, Any]]:
    """Return provider configuration status without exposing any secret values."""
    s = get_settings()
    return [
        {
            "service": "Claim Extraction (LLM)",
            "configured": bool(s.LLM_PROVIDER in {"openai", "openai_compatible"} and s.LLM_API_KEY),
            "provider": s.LLM_PROVIDER if s.LLM_API_KEY else "deterministic_sentence_extractor",
            "status": "CONFIGURED" if (s.LLM_PROVIDER != "none" and s.LLM_API_KEY) else "FALLBACK_DETERMINISTIC",
        },
        {
            "service": "Evidence Search / Fact-Check",
            "configured": bool(
                (s.SEARCH_PROVIDER == "google_factcheck" and s.GOOGLE_FACTCHECK_API_KEY)
                or (s.SEARCH_PROVIDER in {"tavily", "serper"} and s.SEARCH_API_KEY)
            ),
            "provider": s.SEARCH_PROVIDER,
            "status": "CONFIGURED"
            if (
                (s.SEARCH_PROVIDER == "google_factcheck" and s.GOOGLE_FACTCHECK_API_KEY)
                or (s.SEARCH_PROVIDER in {"tavily", "serper"} and s.SEARCH_API_KEY)
            )
            else "UNAVAILABLE",
        },
        {
            "service": "OCR (Tesseract)",
            "configured": s.OCR_PROVIDER != "none",
            "provider": s.OCR_PROVIDER,
            "status": "CONFIGURED" if s.OCR_PROVIDER != "none" else "UNAVAILABLE",
        },
        {
            "service": "Vision Analyzer",
            "configured": bool(s.VISION_PROVIDER in {"openai", "openai_compatible"} and s.VISION_API_KEY),
            "provider": s.VISION_PROVIDER,
            "status": "CONFIGURED" if (s.VISION_PROVIDER != "none" and s.VISION_API_KEY) else "UNAVAILABLE",
        },
        {
            "service": "Speech-to-Text (Whisper)",
            "configured": bool(s.STT_PROVIDER == "openai_whisper" and s.STT_API_KEY),
            "provider": s.STT_PROVIDER,
            "status": "CONFIGURED" if (s.STT_PROVIDER == "openai_whisper" and s.STT_API_KEY) else "UNAVAILABLE",
        },
        {
            "service": "Synthetic Media / Deepfake Detector",
            "configured": False,
            "provider": s.SYNTHETIC_MEDIA_PROVIDER,
            "status": "UNAVAILABLE",
        },
        {
            "service": "Reverse Image Search",
            "configured": False,
            "provider": s.REVERSE_IMAGE_PROVIDER,
            "status": "UNAVAILABLE",
        },
    ]
