from __future__ import annotations

from fastapi import APIRouter, BackgroundTasks, Depends, File, Form, HTTPException, Request, UploadFile, status
from sqlalchemy.orm import Session, joinedload

from app.core.config import get_settings
from app.core.rate_limit import client_identifier, rate_limiter
from app.core.security import get_current_user
from app.db.session import get_db
from app.media.upload_validator import validate_and_store_upload
from app.models.entities import (
    AnalysisRecord,
    ExtractedClaim,
    UploadedFile,
    User,
    UserActivity,
)
from app.schemas.analysis import (
    AnalysisDetailResponse,
    AnalysisStatusResponse,
    ClaimVerifyRequest,
    TextAnalysisRequest,
)
from app.services.analysis_service import (
    run_audio_analysis,
    run_image_analysis,
    run_text_analysis,
    run_video_analysis,
)
from app.verification.engine import VerificationEngine

router = APIRouter(tags=["analysis"])


def _load_analysis_detail(db: Session, analysis_id: str, user_id: str) -> AnalysisRecord:
    record = (
        db.query(AnalysisRecord)
        .options(
            joinedload(AnalysisRecord.uploaded_file),
            joinedload(AnalysisRecord.service_runs),
            joinedload(AnalysisRecord.claims).joinedload(ExtractedClaim.verification),
            joinedload(AnalysisRecord.claims).joinedload(ExtractedClaim.evidence_sources),
        )
        .filter(AnalysisRecord.id == analysis_id, AnalysisRecord.user_id == user_id)
        .first()
    )
    if not record:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Analysis record not found.",
        )
    return record


@router.post("/analyze/text", response_model=AnalysisDetailResponse, status_code=status.HTTP_201_CREATED)
async def analyze_text(
    payload: TextAnalysisRequest,
    request: Request,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> AnalysisDetailResponse:
    s = get_settings()
    rate_limiter.check(f"analyze:{current_user.id}:{client_identifier(request)}", s.RATE_LIMIT_PER_MINUTE)

    title = (payload.title or payload.text.strip()[:72]).strip()
    record = AnalysisRecord(
        user_id=current_user.id,
        title=title,
        modality="text",
        status="PROCESSING",
        language_requested=payload.language,
        input_text=payload.text.strip(),
        context_text=payload.context.strip() if payload.context else None,
        source_url=payload.source_url.strip() if payload.source_url else None,
        progress_percent=10,
        current_stage="Queued for verification",
    )
    db.add(record)
    db.flush()
    db.add(
        UserActivity(
            user_id=current_user.id,
            action="ANALYSIS_CREATED",
            resource_type="analysis",
            resource_id=record.id,
            details_json={"modality": "text"},
        )
    )
    db.commit()

    await run_text_analysis(record.id, payload.text.strip(), payload.language)
    db.expire_all()
    loaded = _load_analysis_detail(db, record.id, current_user.id)
    return AnalysisDetailResponse.model_validate(loaded)


@router.post("/verify/claim")
async def verify_single_claim(
    payload: ClaimVerifyRequest,
    request: Request,
    current_user: User = Depends(get_current_user),
) -> dict:
    s = get_settings()
    rate_limiter.check(f"verify:{current_user.id}:{client_identifier(request)}", s.RATE_LIMIT_PER_MINUTE)

    output = await VerificationEngine().verify_text(payload.claim.strip(), payload.language)
    return {
        "claim": payload.claim.strip(),
        "language_detected": output.language_detected,
        "verdict": output.overall_decision.verdict,
        "evidence_strength": output.overall_decision.evidence_strength,
        "model_confidence": output.model_confidence,
        "rationale": output.overall_decision.rationale,
        "service_runs": output.service_runs,
        "limitations": output.limitations,
    }


@router.post("/analyze/image", response_model=AnalysisDetailResponse, status_code=status.HTTP_201_CREATED)
async def analyze_image(
    request: Request,
    file: UploadFile = File(...),
    title: str = Form(default=""),
    language: str = Form(default="auto"),
    context: str = Form(default=""),
    source_url: str = Form(default=""),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> AnalysisDetailResponse:
    s = get_settings()
    rate_limiter.check(f"analyze:{current_user.id}:{client_identifier(request)}", s.RATE_LIMIT_PER_MINUTE)

    validated = await validate_and_store_upload(file, "image")
    uploaded = UploadedFile(
        user_id=current_user.id,
        modality="image",
        storage_key=validated.storage_key,
        original_filename=validated.original_filename,
        content_type=validated.content_type,
        detected_mime=validated.detected_mime,
        file_size_bytes=validated.file_size_bytes,
        sha256_hash=validated.sha256_hash,
    )
    db.add(uploaded)
    db.flush()

    record = AnalysisRecord(
        user_id=current_user.id,
        uploaded_file_id=uploaded.id,
        title=(title.strip() or f"Image Analysis — {validated.original_filename}")[:200],
        modality="image",
        status="PROCESSING",
        language_requested=language if language in {"auto", "en", "te", "hi"} else "auto",
        context_text=context.strip() or None,
        source_url=source_url.strip() or None,
        progress_percent=10,
        current_stage="Uploaded; inspecting image",
    )
    db.add(record)
    db.flush()
    db.add(
        UserActivity(
            user_id=current_user.id,
            action="ANALYSIS_CREATED",
            resource_type="analysis",
            resource_id=record.id,
            details_json={"modality": "image"},
        )
    )
    db.commit()

    await run_image_analysis(record.id, uploaded.id, record.language_requested)
    db.expire_all()
    loaded = _load_analysis_detail(db, record.id, current_user.id)
    return AnalysisDetailResponse.model_validate(loaded)


@router.post("/analyze/video", response_model=AnalysisStatusResponse, status_code=status.HTTP_202_ACCEPTED)
async def analyze_video(
    request: Request,
    background_tasks: BackgroundTasks,
    file: UploadFile = File(...),
    title: str = Form(default=""),
    language: str = Form(default="auto"),
    context: str = Form(default=""),
    source_url: str = Form(default=""),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> AnalysisStatusResponse:
    s = get_settings()
    rate_limiter.check(f"analyze:{current_user.id}:{client_identifier(request)}", s.RATE_LIMIT_PER_MINUTE)

    validated = await validate_and_store_upload(file, "video")
    uploaded = UploadedFile(
        user_id=current_user.id,
        modality="video",
        storage_key=validated.storage_key,
        original_filename=validated.original_filename,
        content_type=validated.content_type,
        detected_mime=validated.detected_mime,
        file_size_bytes=validated.file_size_bytes,
        sha256_hash=validated.sha256_hash,
    )
    db.add(uploaded)
    db.flush()

    record = AnalysisRecord(
        user_id=current_user.id,
        uploaded_file_id=uploaded.id,
        title=(title.strip() or f"Video Analysis — {validated.original_filename}")[:200],
        modality="video",
        status="PENDING",
        language_requested=language if language in {"auto", "en", "te", "hi"} else "auto",
        context_text=context.strip() or None,
        source_url=source_url.strip() or None,
        progress_percent=5,
        current_stage="Queued for asynchronous processing",
    )
    db.add(record)
    db.commit()

    background_tasks.add_task(run_video_analysis, record.id, uploaded.id, record.language_requested)
    return AnalysisStatusResponse(
        id=record.id,
        status=record.status,
        progress_percent=record.progress_percent,
        current_stage=record.current_stage,
        verdict=None,
    )


@router.post("/analyze/audio", response_model=AnalysisStatusResponse, status_code=status.HTTP_202_ACCEPTED)
async def analyze_audio(
    request: Request,
    background_tasks: BackgroundTasks,
    file: UploadFile = File(...),
    title: str = Form(default=""),
    language: str = Form(default="auto"),
    context: str = Form(default=""),
    source_url: str = Form(default=""),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> AnalysisStatusResponse:
    s = get_settings()
    rate_limiter.check(f"analyze:{current_user.id}:{client_identifier(request)}", s.RATE_LIMIT_PER_MINUTE)

    validated = await validate_and_store_upload(file, "audio")
    uploaded = UploadedFile(
        user_id=current_user.id,
        modality="audio",
        storage_key=validated.storage_key,
        original_filename=validated.original_filename,
        content_type=validated.content_type,
        detected_mime=validated.detected_mime,
        file_size_bytes=validated.file_size_bytes,
        sha256_hash=validated.sha256_hash,
    )
    db.add(uploaded)
    db.flush()

    record = AnalysisRecord(
        user_id=current_user.id,
        uploaded_file_id=uploaded.id,
        title=(title.strip() or f"Audio Analysis — {validated.original_filename}")[:200],
        modality="audio",
        status="PENDING",
        language_requested=language if language in {"auto", "en", "te", "hi"} else "auto",
        context_text=context.strip() or None,
        source_url=source_url.strip() or None,
        progress_percent=5,
        current_stage="Queued for asynchronous processing",
    )
    db.add(record)
    db.commit()

    background_tasks.add_task(run_audio_analysis, record.id, uploaded.id, record.language_requested)
    return AnalysisStatusResponse(
        id=record.id,
        status=record.status,
        progress_percent=record.progress_percent,
        current_stage=record.current_stage,
        verdict=None,
    )


@router.get("/analyze/{analysis_id}/status", response_model=AnalysisStatusResponse)
def get_analysis_status(
    analysis_id: str,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> AnalysisStatusResponse:
    record = (
        db.query(AnalysisRecord)
        .filter(AnalysisRecord.id == analysis_id, AnalysisRecord.user_id == current_user.id)
        .first()
    )
    if not record:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Analysis record not found.")
    return AnalysisStatusResponse(
        id=record.id,
        status=record.status,
        progress_percent=record.progress_percent,
        current_stage=record.current_stage,
        verdict=record.verdict,  # type: ignore[arg-type]
        error_message=record.error_message,
    )
