from __future__ import annotations

from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from typing import Any, Literal

ServiceStatus = Literal["COMPLETED", "UNAVAILABLE", "FAILED", "SKIPPED"]


@dataclass
class ProviderResult:
    status: ServiceStatus
    provider_name: str
    data: dict[str, Any] = field(default_factory=dict)
    detail: str | None = None
    version: str | None = None
    duration_ms: int | None = None


@dataclass
class EvidenceCandidate:
    title: str
    url: str
    publisher: str | None
    published_at: str | None
    excerpt: str
    source_type: Literal["PRIMARY", "FACT_CHECK", "NEWS", "SECONDARY"]
    stance: Literal["SUPPORTING", "CONTRADICTING", "QUALIFYING", "NEUTRAL"]
    provider_name: str
    credibility_notes: str | None = None


class ClaimExtractor(ABC):
    name: str = "unconfigured"

    @abstractmethod
    async def extract_claims(self, text: str, language: str = "auto") -> ProviderResult:
        """Extract atomic factual claims from text."""


class EvidenceSearchProvider(ABC):
    name: str = "unconfigured"

    @abstractmethod
    async def search(self, query: str, language: str = "auto") -> ProviderResult:
        """Retrieve verifiable evidence candidates from real configured sources."""


class TextClassifier(ABC):
    name: str = "unconfigured"

    @abstractmethod
    async def classify_tone(self, text: str, language: str = "auto") -> ProviderResult:
        """Optional sentiment/tone analysis. Never a truth signal."""


class VisionAnalyzer(ABC):
    name: str = "unconfigured"

    @abstractmethod
    async def analyze_image(
        self, image_path: str, caption: str | None = None
    ) -> ProviderResult:
        """Describe visual content and evaluate consistency with optional caption."""


class OCRProvider(ABC):
    name: str = "unconfigured"

    @abstractmethod
    def extract_text(self, image_path: str, language: str = "auto") -> ProviderResult:
        """Extract visible text from an image."""


class SpeechToTextProvider(ABC):
    name: str = "unconfigured"

    @abstractmethod
    async def transcribe(self, audio_path: str, language: str = "auto") -> ProviderResult:
        """Transcribe speech with optional timestamps."""


class SyntheticMediaDetector(ABC):
    name: str = "unconfigured"
    version: str = "n/a"

    @abstractmethod
    async def analyze(self, file_path: str, modality: str) -> ProviderResult:
        """Return synthetic-media indicators (never definitive proof)."""


class ReverseImageSearchProvider(ABC):
    name: str = "unconfigured"

    @abstractmethod
    async def search(self, image_path: str) -> ProviderResult:
        """Perform reverse image search if configured."""


class EvidenceSummarizer(ABC):
    name: str = "unconfigured"

    @abstractmethod
    async def evaluate_claim(
        self,
        claim_text: str,
        evidence: list[EvidenceCandidate],
        language: str = "auto",
    ) -> ProviderResult:
        """Compare claim strictly against retrieved evidence."""
