from __future__ import annotations

import uuid
from datetime import UTC, datetime
from typing import Any

from sqlalchemy import (
    JSON,
    Boolean,
    DateTime,
    Float,
    ForeignKey,
    Index,
    Integer,
    String,
    Text,
    UniqueConstraint,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.session import Base


def _uuid() -> str:
    return str(uuid.uuid4())


def _utcnow() -> datetime:
    return datetime.now(UTC)


class TimestampMixin:
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=_utcnow, nullable=False
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=_utcnow, onupdate=_utcnow, nullable=False
    )


class User(Base, TimestampMixin):
    __tablename__ = "users"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=_uuid)
    email: Mapped[str] = mapped_column(String(255), unique=True, index=True, nullable=False)
    full_name: Mapped[str] = mapped_column(String(120), nullable=False)
    password_hash: Mapped[str] = mapped_column(String(255), nullable=False)
    role: Mapped[str] = mapped_column(String(20), default="user", nullable=False)  # user | admin
    organization: Mapped[str | None] = mapped_column(String(120), nullable=True)
    preferred_language: Mapped[str] = mapped_column(String(16), default="auto", nullable=False)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    last_login_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)

    analyses: Mapped[list[AnalysisRecord]] = relationship(
        back_populates="user", cascade="all, delete-orphan"
    )
    files: Mapped[list[UploadedFile]] = relationship(
        back_populates="user", cascade="all, delete-orphan"
    )
    activities: Mapped[list[UserActivity]] = relationship(
        back_populates="user", cascade="all, delete-orphan"
    )


class UploadedFile(Base, TimestampMixin):
    __tablename__ = "uploaded_files"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=_uuid)
    user_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("users.id", ondelete="CASCADE"), index=True, nullable=False
    )
    modality: Mapped[str] = mapped_column(String(20), nullable=False)  # image | video | audio
    storage_key: Mapped[str] = mapped_column(String(255), unique=True, nullable=False)
    original_filename: Mapped[str] = mapped_column(String(255), nullable=False)
    content_type: Mapped[str] = mapped_column(String(120), nullable=False)
    detected_mime: Mapped[str] = mapped_column(String(120), nullable=False)
    file_size_bytes: Mapped[int] = mapped_column(Integer, nullable=False)
    sha256_hash: Mapped[str] = mapped_column(String(64), index=True, nullable=False)
    metadata_json: Mapped[dict[str, Any]] = mapped_column(JSON, default=dict, nullable=False)
    is_deleted: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)

    user: Mapped[User] = relationship(back_populates="files")


class AnalysisRecord(Base, TimestampMixin):
    __tablename__ = "analysis_records"
    __table_args__ = (
        Index("ix_analysis_user_created", "user_id", "created_at"),
        Index("ix_analysis_verdict_modality", "verdict", "modality"),
    )

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=_uuid)
    user_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("users.id", ondelete="CASCADE"), index=True, nullable=False
    )
    uploaded_file_id: Mapped[str | None] = mapped_column(
        String(36), ForeignKey("uploaded_files.id", ondelete="SET NULL"), nullable=True
    )
    title: Mapped[str] = mapped_column(String(200), nullable=False)
    modality: Mapped[str] = mapped_column(String(20), index=True, nullable=False)  # text|image|video|audio
    status: Mapped[str] = mapped_column(
        String(20), index=True, default="PENDING", nullable=False
    )  # PENDING|PROCESSING|COMPLETED|PARTIAL|FAILED
    verdict: Mapped[str | None] = mapped_column(
        String(20), index=True, nullable=True
    )  # VERIFIED|MISLEADING|UNVERIFIED|MIXED
    model_confidence: Mapped[float | None] = mapped_column(Float, nullable=True)
    evidence_strength: Mapped[str] = mapped_column(
        String(20), default="INSUFFICIENT", nullable=False
    )  # STRONG|MODERATE|LIMITED|INSUFFICIENT
    language_requested: Mapped[str] = mapped_column(String(16), default="auto", nullable=False)
    language_detected: Mapped[str | None] = mapped_column(String(32), nullable=True)
    input_text: Mapped[str | None] = mapped_column(Text, nullable=True)
    context_text: Mapped[str | None] = mapped_column(Text, nullable=True)
    source_url: Mapped[str | None] = mapped_column(String(1024), nullable=True)
    extracted_text: Mapped[str | None] = mapped_column(Text, nullable=True)
    summary: Mapped[str | None] = mapped_column(Text, nullable=True)
    explanation: Mapped[str | None] = mapped_column(Text, nullable=True)
    limitations_json: Mapped[list[str]] = mapped_column(JSON, default=list, nullable=False)
    media_findings_json: Mapped[dict[str, Any]] = mapped_column(JSON, default=dict, nullable=False)
    credibility_factors_json: Mapped[list[dict[str, Any]]] = mapped_column(
        JSON, default=list, nullable=False
    )
    processing_duration_ms: Mapped[int | None] = mapped_column(Integer, nullable=True)
    progress_percent: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    current_stage: Mapped[str] = mapped_column(String(120), default="Queued", nullable=False)
    error_message: Mapped[str | None] = mapped_column(Text, nullable=True)
    is_sample_data: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    completed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)

    user: Mapped[User] = relationship(back_populates="analyses")
    uploaded_file: Mapped[UploadedFile | None] = relationship()
    claims: Mapped[list[ExtractedClaim]] = relationship(
        back_populates="analysis", cascade="all, delete-orphan"
    )
    service_runs: Mapped[list[AnalysisServiceRun]] = relationship(
        back_populates="analysis", cascade="all, delete-orphan"
    )
    feedback_items: Mapped[list[Feedback]] = relationship(
        back_populates="analysis", cascade="all, delete-orphan"
    )
    reports: Mapped[list[GeneratedReport]] = relationship(
        back_populates="analysis", cascade="all, delete-orphan"
    )


class ExtractedClaim(Base, TimestampMixin):
    __tablename__ = "extracted_claims"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=_uuid)
    analysis_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("analysis_records.id", ondelete="CASCADE"), index=True, nullable=False
    )
    claim_index: Mapped[int] = mapped_column(Integer, nullable=False)
    original_text: Mapped[str] = mapped_column(Text, nullable=False)
    normalized_text: Mapped[str] = mapped_column(Text, nullable=False)
    language: Mapped[str | None] = mapped_column(String(32), nullable=True)
    verifiability: Mapped[str] = mapped_column(
        String(32), default="FACTUAL", nullable=False
    )  # FACTUAL|OPINION|UNVERIFIABLE
    timestamp_start_sec: Mapped[float | None] = mapped_column(Float, nullable=True)
    timestamp_end_sec: Mapped[float | None] = mapped_column(Float, nullable=True)

    analysis: Mapped[AnalysisRecord] = relationship(back_populates="claims")
    verification: Mapped[VerificationResult | None] = relationship(
        back_populates="claim", uselist=False, cascade="all, delete-orphan"
    )
    evidence_sources: Mapped[list[EvidenceSource]] = relationship(
        back_populates="claim", cascade="all, delete-orphan"
    )


class VerificationResult(Base, TimestampMixin):
    __tablename__ = "verification_results"
    __table_args__ = (UniqueConstraint("claim_id", name="uq_verification_claim"),)

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=_uuid)
    claim_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("extracted_claims.id", ondelete="CASCADE"), index=True, nullable=False
    )
    verdict: Mapped[str] = mapped_column(String(20), nullable=False)
    evidence_strength: Mapped[str] = mapped_column(String(20), default="INSUFFICIENT", nullable=False)
    model_confidence: Mapped[float | None] = mapped_column(Float, nullable=True)
    rationale: Mapped[str] = mapped_column(Text, nullable=False)
    method: Mapped[str] = mapped_column(String(64), default="evidence_policy", nullable=False)

    claim: Mapped[ExtractedClaim] = relationship(back_populates="verification")


class EvidenceSource(Base, TimestampMixin):
    __tablename__ = "evidence_sources"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=_uuid)
    claim_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("extracted_claims.id", ondelete="CASCADE"), index=True, nullable=False
    )
    stance: Mapped[str] = mapped_column(
        String(24), default="NEUTRAL", nullable=False
    )  # SUPPORTING|CONTRADICTING|QUALIFYING|NEUTRAL
    title: Mapped[str] = mapped_column(String(500), nullable=False)
    url: Mapped[str] = mapped_column(String(1024), nullable=False)
    publisher: Mapped[str | None] = mapped_column(String(255), nullable=True)
    published_at: Mapped[str | None] = mapped_column(String(64), nullable=True)
    retrieved_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=_utcnow, nullable=False
    )
    source_type: Mapped[str] = mapped_column(
        String(32), default="SECONDARY", nullable=False
    )  # PRIMARY|FACT_CHECK|NEWS|SECONDARY
    excerpt: Mapped[str] = mapped_column(Text, nullable=False)
    credibility_notes: Mapped[str | None] = mapped_column(Text, nullable=True)
    provider_name: Mapped[str] = mapped_column(String(64), nullable=False)

    claim: Mapped[ExtractedClaim] = relationship(back_populates="evidence_sources")


class AnalysisServiceRun(Base, TimestampMixin):
    __tablename__ = "analysis_service_runs"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=_uuid)
    analysis_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("analysis_records.id", ondelete="CASCADE"), index=True, nullable=False
    )
    service_name: Mapped[str] = mapped_column(String(80), nullable=False)
    provider_name: Mapped[str] = mapped_column(String(80), nullable=False)
    status: Mapped[str] = mapped_column(
        String(24), nullable=False
    )  # COMPLETED|UNAVAILABLE|FAILED|SKIPPED
    duration_ms: Mapped[int | None] = mapped_column(Integer, nullable=True)
    detail: Mapped[str | None] = mapped_column(Text, nullable=True)
    version: Mapped[str | None] = mapped_column(String(64), nullable=True)

    analysis: Mapped[AnalysisRecord] = relationship(back_populates="service_runs")


class Feedback(Base, TimestampMixin):
    __tablename__ = "feedback"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=_uuid)
    analysis_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("analysis_records.id", ondelete="CASCADE"), index=True, nullable=False
    )
    user_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("users.id", ondelete="CASCADE"), index=True, nullable=False
    )
    helpful: Mapped[bool] = mapped_column(Boolean, nullable=False)
    comment: Mapped[str | None] = mapped_column(Text, nullable=True)

    analysis: Mapped[AnalysisRecord] = relationship(back_populates="feedback_items")


class UserActivity(Base):
    __tablename__ = "user_activity"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=_uuid)
    user_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("users.id", ondelete="CASCADE"), index=True, nullable=False
    )
    action: Mapped[str] = mapped_column(String(80), index=True, nullable=False)
    resource_type: Mapped[str | None] = mapped_column(String(50), nullable=True)
    resource_id: Mapped[str | None] = mapped_column(String(36), nullable=True)
    details_json: Mapped[dict[str, Any]] = mapped_column(JSON, default=dict, nullable=False)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=_utcnow, index=True, nullable=False
    )

    user: Mapped[User] = relationship(back_populates="activities")


class GeneratedReport(Base, TimestampMixin):
    __tablename__ = "generated_reports"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=_uuid)
    analysis_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("analysis_records.id", ondelete="CASCADE"), index=True, nullable=False
    )
    user_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("users.id", ondelete="CASCADE"), index=True, nullable=False
    )
    storage_key: Mapped[str] = mapped_column(String(255), unique=True, nullable=False)
    file_size_bytes: Mapped[int] = mapped_column(Integer, nullable=False)

    analysis: Mapped[AnalysisRecord] = relationship(back_populates="reports")


class BackgroundJob(Base, TimestampMixin):
    __tablename__ = "background_jobs"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=_uuid)
    analysis_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("analysis_records.id", ondelete="CASCADE"), index=True, nullable=False
    )
    job_type: Mapped[str] = mapped_column(String(40), nullable=False)
    status: Mapped[str] = mapped_column(
        String(24), index=True, default="QUEUED", nullable=False
    )  # QUEUED|RUNNING|COMPLETED|FAILED
    attempts: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    last_error: Mapped[str | None] = mapped_column(Text, nullable=True)
    started_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    finished_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
