from __future__ import annotations

import logging
import time
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

from sqlalchemy.orm import Session

from app.ai.registry import (
    get_ocr_provider,
    get_reverse_image_search_provider,
    get_stt_provider,
    get_synthetic_media_detector,
    get_vision_analyzer,
)
from app.core.config import get_settings
from app.db.session import SessionLocal
from app.media.processors import extract_image_metadata, extract_video_keyframes
from app.models.entities import (
    AnalysisRecord,
    AnalysisServiceRun,
    BackgroundJob,
    EvidenceSource,
    ExtractedClaim,
    UploadedFile,
    VerificationResult,
)
from app.verification.engine import VerificationEngine, VerificationPipelineOutput

logger = logging.getLogger("truthguard.analysis")


def _persist_pipeline_output(
    db: Session,
    record: AnalysisRecord,
    output: VerificationPipelineOutput,
    extra_service_runs: list[dict[str, Any]] | None = None,
    extra_limitations: list[str] | None = None,
    media_findings: dict[str, Any] | None = None,
    extracted_text: str | None = None,
    started_at: float | None = None,
) -> None:
    record.language_detected = output.language_detected
    record.verdict = output.overall_decision.verdict
    record.evidence_strength = output.overall_decision.evidence_strength
    record.model_confidence = output.model_confidence
    record.summary = output.summary
    record.explanation = output.explanation
    record.credibility_factors_json = output.credibility_factors
    record.limitations_json = list(dict.fromkeys((extra_limitations or []) + output.limitations))
    if media_findings is not None:
        record.media_findings_json = media_findings
    if extracted_text is not None:
        record.extracted_text = extracted_text

    all_runs = (extra_service_runs or []) + output.service_runs
    for run in all_runs:
        db.add(
            AnalysisServiceRun(
                analysis_id=record.id,
                service_name=run["service_name"],
                provider_name=run["provider_name"],
                status=run["status"],
                duration_ms=run.get("duration_ms"),
                detail=run.get("detail"),
                version=run.get("version"),
            )
        )

    for claim in output.claims:
        db_claim = ExtractedClaim(
            analysis_id=record.id,
            claim_index=claim.claim_index,
            original_text=claim.original_text,
            normalized_text=claim.normalized_text,
            language=claim.language,
            verifiability=claim.verifiability,
        )
        db.add(db_claim)
        db.flush()

        db.add(
            VerificationResult(
                claim_id=db_claim.id,
                verdict=claim.decision.verdict,
                evidence_strength=claim.decision.evidence_strength,
                model_confidence=claim.model_confidence,
                rationale=claim.decision.rationale,
                method=claim.method,
            )
        )

        for src in claim.evidence:
            db.add(
                EvidenceSource(
                    claim_id=db_claim.id,
                    stance=src.stance,
                    title=src.title,
                    url=src.url,
                    publisher=src.publisher,
                    published_at=src.published_at,
                    source_type=src.source_type,
                    excerpt=src.excerpt,
                    credibility_notes=src.credibility_notes,
                    provider_name=src.provider_name,
                )
            )

    if started_at is not None:
        record.processing_duration_ms = int((time.monotonic() - started_at) * 1000)

    has_partial_failure = any(r["status"] in {"FAILED", "UNAVAILABLE"} for r in all_runs)
    record.status = "PARTIAL" if has_partial_failure and output.claims else "COMPLETED"
    if not has_partial_failure:
        record.status = "COMPLETED"
    record.progress_percent = 100
    record.current_stage = "Completed"
    record.completed_at = datetime.now(UTC)
    db.commit()


async def run_text_analysis(analysis_id: str, text: str, language: str = "auto") -> None:
    started = time.monotonic()
    db = SessionLocal()
    try:
        record = db.get(AnalysisRecord, analysis_id)
        if not record:
            return
        record.status = "PROCESSING"
        record.progress_percent = 25
        record.current_stage = "Extracting factual claims"
        db.commit()

        engine = VerificationEngine()
        output = await engine.verify_text(text=text, language=language)
        _persist_pipeline_output(
            db=db,
            record=record,
            output=output,
            extracted_text=text,
            started_at=started,
        )
    except Exception as exc:
        logger.error("Text analysis failed for %s: %s", analysis_id, type(exc).__name__, exc_info=True)
        record = db.get(AnalysisRecord, analysis_id)
        if record:
            record.status = "FAILED"
            record.error_message = "Text analysis encountered an internal error."
            record.current_stage = "Failed"
            db.commit()
    finally:
        db.close()


async def run_image_analysis(analysis_id: str, file_id: str, language: str = "auto") -> None:
    started = time.monotonic()
    db = SessionLocal()
    try:
        record = db.get(AnalysisRecord, analysis_id)
        uploaded = db.get(UploadedFile, file_id)
        if not record or not uploaded:
            return
        record.status = "PROCESSING"
        record.progress_percent = 20
        record.current_stage = "Inspecting image metadata and OCR"
        db.commit()

        image_path = get_settings().upload_path / uploaded.storage_key
        extra_runs: list[dict[str, Any]] = []
        extra_limitations: list[str] = [
            "Image metadata can be missing, stripped, or edited and never proves authenticity on its own."
        ]

        # Metadata
        metadata = extract_image_metadata(image_path)
        uploaded.metadata_json = metadata
        extra_runs.append(
            {
                "service_name": "Image Metadata Extraction",
                "provider_name": "pillow_exif",
                "status": "COMPLETED",
                "duration_ms": None,
                "detail": "Extracted safe basic image metadata.",
                "version": None,
            }
        )

        # OCR
        ocr_res = get_ocr_provider().extract_text(str(image_path), language)
        extra_runs.append(
            {
                "service_name": "OCR Text Extraction",
                "provider_name": ocr_res.provider_name,
                "status": ocr_res.status,
                "duration_ms": ocr_res.duration_ms,
                "detail": ocr_res.detail,
                "version": ocr_res.version,
            }
        )
        ocr_text = str(ocr_res.data.get("text", "")).strip() if ocr_res.status == "COMPLETED" else ""

        # Vision
        record.progress_percent = 50
        record.current_stage = "Running visual observation & indicator checks"
        db.commit()

        vision_res = await get_vision_analyzer().analyze_image(str(image_path), record.context_text)
        extra_runs.append(
            {
                "service_name": "Vision Content Analysis",
                "provider_name": vision_res.provider_name,
                "status": vision_res.status,
                "duration_ms": vision_res.duration_ms,
                "detail": vision_res.detail,
                "version": vision_res.version,
            }
        )

        # Reverse image search (optional)
        rev_res = await get_reverse_image_search_provider().search(str(image_path))
        extra_runs.append(
            {
                "service_name": "Reverse Image Search",
                "provider_name": rev_res.provider_name,
                "status": rev_res.status,
                "duration_ms": rev_res.duration_ms,
                "detail": rev_res.detail,
                "version": rev_res.version,
            }
        )

        # Synthetic media detector (optional)
        syn_res = await get_synthetic_media_detector().analyze(str(image_path), "image")
        extra_runs.append(
            {
                "service_name": "Synthetic Media Indicator",
                "provider_name": syn_res.provider_name,
                "status": syn_res.status,
                "duration_ms": syn_res.duration_ms,
                "detail": syn_res.detail,
                "version": syn_res.version,
            }
        )

        combined_text = "\n".join(part for part in [ocr_text, record.context_text or ""] if part.strip())
        media_findings = {
            "metadata": metadata,
            "ocr_text": ocr_text or None,
            "vision_observations": vision_res.data.get("observations") if vision_res.status == "COMPLETED" else None,
            "synthetic_media_indicator": syn_res.data if syn_res.status == "COMPLETED" else None,
            "reverse_image_results": rev_res.data if rev_res.status == "COMPLETED" else None,
        }

        if combined_text:
            record.progress_percent = 75
            record.current_stage = "Verifying extracted claims"
            db.commit()
            output = await VerificationEngine().verify_text(combined_text, language=language)
        else:
            output = VerificationPipelineOutput(
                language_detected=language if language != "auto" else "unknown",
                claims=[],
                overall_decision=VerificationEngine.__module__ and _unverified_decision(
                    "No verifiable text was extracted via OCR or supplied caption/context."
                ),
                model_confidence=None,
                service_runs=[],
                credibility_factors=[],
                limitations=["No OCR text or caption was available to verify against external sources."],
                summary="Verdict: UNVERIFIED (INSUFFICIENT). No verifiable text or caption was extracted from the image.",
                explanation="Without readable text, supplied context, or a configured vision/reverse-search provider, factual claims cannot be verified.",
            )

        _persist_pipeline_output(
            db=db,
            record=record,
            output=output,
            extra_service_runs=extra_runs,
            extra_limitations=extra_limitations,
            media_findings=media_findings,
            extracted_text=ocr_text or None,
            started_at=started,
        )
    except Exception as exc:
        logger.error("Image analysis failed for %s: %s", analysis_id, type(exc).__name__, exc_info=True)
        record = db.get(AnalysisRecord, analysis_id)
        if record:
            record.status = "FAILED"
            record.error_message = "Image analysis encountered an internal error."
            record.current_stage = "Failed"
            db.commit()
    finally:
        db.close()


async def run_audio_analysis(analysis_id: str, file_id: str, language: str = "auto") -> None:
    started = time.monotonic()
    db = SessionLocal()
    try:
        record = db.get(AnalysisRecord, analysis_id)
        uploaded = db.get(UploadedFile, file_id)
        if not record or not uploaded:
            return
        record.status = "PROCESSING"
        record.progress_percent = 25
        record.current_stage = "Transcribing audio"
        db.commit()

        audio_path = get_settings().upload_path / uploaded.storage_key
        extra_runs: list[dict[str, Any]] = []
        extra_limitations = [
            "TRUTHGUARD AI never identifies real individuals from voice and does not claim speaker authenticity."
        ]

        stt_res = await get_stt_provider().transcribe(str(audio_path), language)
        extra_runs.append(
            {
                "service_name": "Speech-to-Text Transcription",
                "provider_name": stt_res.provider_name,
                "status": stt_res.status,
                "duration_ms": stt_res.duration_ms,
                "detail": stt_res.detail,
                "version": stt_res.version,
            }
        )
        transcript = str(stt_res.data.get("transcript", "")).strip() if stt_res.status == "COMPLETED" else ""
        segments = stt_res.data.get("segments", []) if stt_res.status == "COMPLETED" else []

        syn_res = await get_synthetic_media_detector().analyze(str(audio_path), "audio")
        extra_runs.append(
            {
                "service_name": "Synthetic Speech Indicator",
                "provider_name": syn_res.provider_name,
                "status": syn_res.status,
                "duration_ms": syn_res.duration_ms,
                "detail": syn_res.detail,
                "version": syn_res.version,
            }
        )

        media_findings = {
            "transcript": transcript or None,
            "segments": segments,
            "synthetic_media_indicator": syn_res.data if syn_res.status == "COMPLETED" else None,
        }

        combined = "\n".join(part for part in [transcript, record.context_text or ""] if part.strip())
        if combined:
            record.progress_percent = 70
            record.current_stage = "Verifying spoken claims"
            db.commit()
            output = await VerificationEngine().verify_text(combined, language=language)
        else:
            output = VerificationPipelineOutput(
                language_detected=stt_res.data.get("language") or "unknown",
                claims=[],
                overall_decision=_unverified_decision(
                    "Speech-to-text transcription was unavailable or returned no text, and no context was provided."
                ),
                model_confidence=None,
                service_runs=[],
                credibility_factors=[],
                limitations=["Configure STT_PROVIDER to transcribe spoken audio claims automatically."],
                summary="Verdict: UNVERIFIED (INSUFFICIENT). Audio transcript unavailable.",
                explanation="Without a transcript or supplied context, spoken factual claims cannot be verified.",
            )

        _persist_pipeline_output(
            db=db,
            record=record,
            output=output,
            extra_service_runs=extra_runs,
            extra_limitations=extra_limitations,
            media_findings=media_findings,
            extracted_text=transcript or None,
            started_at=started,
        )
    except Exception as exc:
        logger.error("Audio analysis failed for %s: %s", analysis_id, type(exc).__name__, exc_info=True)
        record = db.get(AnalysisRecord, analysis_id)
        if record:
            record.status = "FAILED"
            record.error_message = "Audio analysis encountered an internal error."
            record.current_stage = "Failed"
            db.commit()
    finally:
        db.close()


async def run_video_analysis(analysis_id: str, file_id: str, language: str = "auto") -> None:
    started = time.monotonic()
    db = SessionLocal()
    try:
        record = db.get(AnalysisRecord, analysis_id)
        uploaded = db.get(UploadedFile, file_id)
        if not record or not uploaded:
            return
        job = BackgroundJob(
            analysis_id=analysis_id,
            job_type="video_analysis",
            status="RUNNING",
            attempts=1,
            started_at=datetime.now(UTC),
        )
        db.add(job)
        record.status = "PROCESSING"
        record.progress_percent = 15
        record.current_stage = "Extracting video keyframes"
        db.commit()

        settings = get_settings()
        video_path = settings.upload_path / uploaded.storage_key
        extra_runs: list[dict[str, Any]] = []
        extra_limitations = [
            "Deepfake or editing manipulation is never claimed unless a validated detector actually ran."
        ]

        kf = extract_video_keyframes(
            video_path,
            interval_seconds=settings.VIDEO_FRAME_INTERVAL_SECONDS,
            max_frames=settings.MAX_VIDEO_FRAMES,
        )
        extra_runs.append(
            {
                "service_name": "Keyframe Extraction (OpenCV)",
                "provider_name": "opencv",
                "status": "COMPLETED" if kf.get("available") else "UNAVAILABLE",
                "duration_ms": None,
                "detail": kf.get("detail"),
                "version": None,
            }
        )

        record.progress_percent = 45
        record.current_stage = "Checking speech transcription & media indicators"
        db.commit()

        stt_res = await get_stt_provider().transcribe(str(video_path), language)
        extra_runs.append(
            {
                "service_name": "Speech-to-Text Transcription",
                "provider_name": stt_res.provider_name,
                "status": stt_res.status,
                "duration_ms": stt_res.duration_ms,
                "detail": stt_res.detail,
                "version": stt_res.version,
            }
        )
        transcript = str(stt_res.data.get("transcript", "")).strip() if stt_res.status == "COMPLETED" else ""

        syn_res = await get_synthetic_media_detector().analyze(str(video_path), "video")
        extra_runs.append(
            {
                "service_name": "Synthetic Video / Deepfake Indicator",
                "provider_name": syn_res.provider_name,
                "status": syn_res.status,
                "duration_ms": syn_res.duration_ms,
                "detail": syn_res.detail,
                "version": syn_res.version,
            }
        )

        media_findings = {
            "keyframes": kf,
            "transcript": transcript or None,
            "segments": stt_res.data.get("segments", []) if stt_res.status == "COMPLETED" else [],
            "synthetic_media_indicator": syn_res.data if syn_res.status == "COMPLETED" else None,
        }

        combined = "\n".join(part for part in [transcript, record.context_text or ""] if part.strip())
        if combined:
            record.progress_percent = 75
            record.current_stage = "Verifying extracted claims"
            db.commit()
            output = await VerificationEngine().verify_text(combined, language=language)
        else:
            output = VerificationPipelineOutput(
                language_detected=language if language != "auto" else "unknown",
                claims=[],
                overall_decision=_unverified_decision(
                    "No transcript or caption context was available to extract verifiable factual claims."
                ),
                model_confidence=None,
                service_runs=[],
                credibility_factors=[],
                limitations=["Configure STT_PROVIDER and/or VISION_PROVIDER for automated video claim extraction."],
                summary="Verdict: UNVERIFIED (INSUFFICIENT). No verifiable claims extracted from video.",
                explanation="Keyframe inspection completed where supported, but no transcript or context claims were available for fact verification.",
            )

        _persist_pipeline_output(
            db=db,
            record=record,
            output=output,
            extra_service_runs=extra_runs,
            extra_limitations=extra_limitations,
            media_findings=media_findings,
            extracted_text=transcript or None,
            started_at=started,
        )
        job.status = "COMPLETED"
        job.finished_at = datetime.now(UTC)
        db.commit()
    except Exception as exc:
        logger.error("Video analysis failed for %s: %s", analysis_id, type(exc).__name__, exc_info=True)
        record = db.get(AnalysisRecord, analysis_id)
        if record:
            record.status = "FAILED"
            record.error_message = "Video analysis encountered an internal error."
            record.current_stage = "Failed"
            db.commit()
    finally:
        db.close()


def _unverified_decision(rationale: str):
    from app.verification.verdict_policy import VerdictDecision

    return VerdictDecision(
        verdict="UNVERIFIED",
        evidence_strength="INSUFFICIENT",
        rationale=rationale,
    )
