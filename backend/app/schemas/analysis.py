from __future__ import annotations

from datetime import datetime
from typing import Any, Literal

from pydantic import BaseModel, Field

VerdictType = Literal["VERIFIED", "MISLEADING", "UNVERIFIED", "MIXED"]
ModalityType = Literal["text", "image", "video", "audio"]
EvidenceStrengthType = Literal["STRONG", "MODERATE", "LIMITED", "INSUFFICIENT"]
ServiceStatusType = Literal["COMPLETED", "UNAVAILABLE", "FAILED", "SKIPPED"]


class TextAnalysisRequest(BaseModel):
    text: str = Field(min_length=10, max_length=25000)
    title: str | None = Field(default=None, max_length=200)
    language: Literal["auto", "en", "te", "hi"] = "auto"
    context: str | None = Field(default=None, max_length=2000)
    source_url: str | None = Field(default=None, max_length=1024)
    include_sentiment: bool = False


class ClaimVerifyRequest(BaseModel):
    claim: str = Field(min_length=5, max_length=2000)
    language: Literal["auto", "en", "te", "hi"] = "auto"


class EvidenceSourceResponse(BaseModel):
    id: str
    stance: str
    title: str
    url: str
    publisher: str | None = None
    published_at: str | None = None
    retrieved_at: datetime
    source_type: str
    excerpt: str
    credibility_notes: str | None = None
    provider_name: str

    model_config = {"from_attributes": True}


class VerificationResultResponse(BaseModel):
    verdict: VerdictType
    evidence_strength: EvidenceStrengthType
    model_confidence: float | None = None
    rationale: str
    method: str

    model_config = {"from_attributes": True}


class ExtractedClaimResponse(BaseModel):
    id: str
    claim_index: int
    original_text: str
    normalized_text: str
    language: str | None = None
    verifiability: str
    timestamp_start_sec: float | None = None
    timestamp_end_sec: float | None = None
    verification: VerificationResultResponse | None = None
    evidence_sources: list[EvidenceSourceResponse] = []

    model_config = {"from_attributes": True}


class ServiceRunResponse(BaseModel):
    id: str
    service_name: str
    provider_name: str
    status: ServiceStatusType
    duration_ms: int | None = None
    detail: str | None = None
    version: str | None = None

    model_config = {"from_attributes": True}


class UploadedFileSummary(BaseModel):
    id: str
    modality: str
    original_filename: str
    detected_mime: str
    file_size_bytes: int
    sha256_hash: str
    metadata_json: dict[str, Any] = {}

    model_config = {"from_attributes": True}


class AnalysisSummaryResponse(BaseModel):
    id: str
    title: str
    modality: ModalityType
    status: str
    verdict: VerdictType | None = None
    model_confidence: float | None = None
    evidence_strength: EvidenceStrengthType
    language_requested: str
    language_detected: str | None = None
    progress_percent: int
    current_stage: str
    processing_duration_ms: int | None = None
    is_sample_data: bool = False
    created_at: datetime
    completed_at: datetime | None = None

    model_config = {"from_attributes": True}


class AnalysisDetailResponse(AnalysisSummaryResponse):
    input_text: str | None = None
    context_text: str | None = None
    source_url: str | None = None
    extracted_text: str | None = None
    summary: str | None = None
    explanation: str | None = None
    limitations_json: list[str] = []
    media_findings_json: dict[str, Any] = {}
    credibility_factors_json: list[dict[str, Any]] = []
    error_message: str | None = None
    uploaded_file: UploadedFileSummary | None = None
    claims: list[ExtractedClaimResponse] = []
    service_runs: list[ServiceRunResponse] = []

    model_config = {"from_attributes": True}


class AnalysisStatusResponse(BaseModel):
    id: str
    status: str
    progress_percent: int
    current_stage: str
    verdict: VerdictType | None = None
    error_message: str | None = None


class FeedbackRequest(BaseModel):
    analysis_id: str
    helpful: bool
    comment: str | None = Field(default=None, max_length=2000)


class FeedbackResponse(BaseModel):
    id: str
    analysis_id: str
    helpful: bool
    comment: str | None = None
    created_at: datetime

    model_config = {"from_attributes": True}


class DashboardStatsResponse(BaseModel):
    total_analyses: int
    verified: int
    misleading: int
    unverified: int
    mixed: int
    media_analyses: int
    recent_activity: list[AnalysisSummaryResponse]
    daily_trend: list[dict[str, Any]]
    verdict_distribution: list[dict[str, Any]]
    modality_distribution: list[dict[str, Any]]


class AnalyticsResponse(BaseModel):
    total_analyses: int
    daily_trend: list[dict[str, Any]]
    weekly_trend: list[dict[str, Any]]
    monthly_trend: list[dict[str, Any]]
    verdict_distribution: list[dict[str, Any]]
    modality_distribution: list[dict[str, Any]]
    evidence_strength_distribution: list[dict[str, Any]]
    evaluation_note: str
