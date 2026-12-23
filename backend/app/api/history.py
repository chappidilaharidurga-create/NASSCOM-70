from __future__ import annotations

import math
from collections import Counter
from datetime import datetime, timedelta

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy import asc, desc, or_
from sqlalchemy.orm import Session, joinedload

from app.core.security import get_current_user
from app.db.session import get_db
from app.media.upload_validator import delete_stored_file
from app.models.entities import AnalysisRecord, ExtractedClaim, UploadedFile, User, UserActivity
from app.schemas.analysis import (
    AnalysisDetailResponse,
    AnalysisSummaryResponse,
    AnalyticsResponse,
    DashboardStatsResponse,
)
from app.schemas.common import MessageResponse, PaginatedResponse

router = APIRouter(tags=["history"])


@router.get("/history", response_model=PaginatedResponse[AnalysisSummaryResponse])
def list_history(
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=10, ge=1, le=100),
    search: str = Query(default="", max_length=200),
    modality: str | None = Query(default=None),
    verdict: str | None = Query(default=None),
    status_filter: str | None = Query(default=None, alias="status"),
    date_from: str | None = Query(default=None),
    date_to: str | None = Query(default=None),
    sort: str = Query(default="newest"),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> PaginatedResponse[AnalysisSummaryResponse]:
    q = db.query(AnalysisRecord).filter(AnalysisRecord.user_id == current_user.id)

    if search.strip():
        like = f"%{search.strip()}%"
        q = q.filter(
            or_(
                AnalysisRecord.title.ilike(like),
                AnalysisRecord.input_text.ilike(like),
                AnalysisRecord.extracted_text.ilike(like),
            )
        )
    if modality in {"text", "image", "video", "audio"}:
        q = q.filter(AnalysisRecord.modality == modality)
    if verdict in {"VERIFIED", "MISLEADING", "UNVERIFIED", "MIXED"}:
        q = q.filter(AnalysisRecord.verdict == verdict)
    if status_filter in {"PENDING", "PROCESSING", "COMPLETED", "PARTIAL", "FAILED"}:
        q = q.filter(AnalysisRecord.status == status_filter)
    if date_from:
        try:
            q = q.filter(AnalysisRecord.created_at >= datetime.fromisoformat(date_from))
        except ValueError:
            pass
    if date_to:
        try:
            end_dt = datetime.fromisoformat(date_to) + timedelta(days=1)
            q = q.filter(AnalysisRecord.created_at < end_dt)
        except ValueError:
            pass

    total = q.count()
    order_clause = asc(AnalysisRecord.created_at) if sort == "oldest" else desc(AnalysisRecord.created_at)
    items = (
        q.order_by(order_clause)
        .offset((page - 1) * page_size)
        .limit(page_size)
        .all()
    )
    total_pages = max(1, math.ceil(total / page_size)) if total else 1
    return PaginatedResponse(
        items=[AnalysisSummaryResponse.model_validate(i) for i in items],
        total=total,
        page=page,
        page_size=page_size,
        total_pages=total_pages,
    )


@router.get("/history/{analysis_id}", response_model=AnalysisDetailResponse)
def get_history_detail(
    analysis_id: str,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> AnalysisDetailResponse:
    record = (
        db.query(AnalysisRecord)
        .options(
            joinedload(AnalysisRecord.uploaded_file),
            joinedload(AnalysisRecord.service_runs),
            joinedload(AnalysisRecord.claims).joinedload(ExtractedClaim.verification),
            joinedload(AnalysisRecord.claims).joinedload(ExtractedClaim.evidence_sources),
        )
        .filter(AnalysisRecord.id == analysis_id, AnalysisRecord.user_id == current_user.id)
        .first()
    )
    if not record:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Analysis record not found.")
    return AnalysisDetailResponse.model_validate(record)


@router.delete("/history/{analysis_id}", response_model=MessageResponse)
def delete_history_record(
    analysis_id: str,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> MessageResponse:
    record = (
        db.query(AnalysisRecord)
        .filter(AnalysisRecord.id == analysis_id, AnalysisRecord.user_id == current_user.id)
        .first()
    )
    if not record:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Analysis record not found.")

    uploaded_file_id = record.uploaded_file_id
    if uploaded_file_id:
        uploaded = db.get(UploadedFile, uploaded_file_id)
        if uploaded and uploaded.user_id == current_user.id:
            delete_stored_file(uploaded.storage_key)
            db.delete(uploaded)

    db.delete(record)
    db.add(
        UserActivity(
            user_id=current_user.id,
            action="ANALYSIS_DELETED",
            resource_type="analysis",
            resource_id=analysis_id,
        )
    )
    db.commit()
    return MessageResponse(message="Analysis record and associated uploaded file deleted.")


@router.get("/dashboard/stats", response_model=DashboardStatsResponse)
def get_dashboard_stats(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> DashboardStatsResponse:
    # Exclude sample data from live user analytics
    records = (
        db.query(AnalysisRecord)
        .filter(AnalysisRecord.user_id == current_user.id, AnalysisRecord.is_sample_data.is_(False))
        .order_by(desc(AnalysisRecord.created_at))
        .all()
    )
    verdict_counts = Counter(r.verdict for r in records if r.verdict)
    modality_counts = Counter(r.modality for r in records)
    daily_counts = Counter(r.created_at.strftime("%Y-%m-%d") for r in records)

    return DashboardStatsResponse(
        total_analyses=len(records),
        verified=verdict_counts.get("VERIFIED", 0),
        misleading=verdict_counts.get("MISLEADING", 0),
        unverified=verdict_counts.get("UNVERIFIED", 0),
        mixed=verdict_counts.get("MIXED", 0),
        media_analyses=sum(1 for r in records if r.modality in {"image", "video", "audio"}),
        recent_activity=[AnalysisSummaryResponse.model_validate(r) for r in records[:6]],
        daily_trend=[{"date": d, "count": daily_counts[d]} for d in sorted(daily_counts.keys())[-14:]],
        verdict_distribution=[
            {"name": k, "value": verdict_counts.get(k, 0)}
            for k in ["VERIFIED", "MISLEADING", "UNVERIFIED", "MIXED"]
        ],
        modality_distribution=[
            {"name": k.upper(), "value": modality_counts.get(k, 0)}
            for k in ["text", "image", "video", "audio"]
        ],
    )


@router.get("/analytics", response_model=AnalyticsResponse)
def get_analytics(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> AnalyticsResponse:
    records = (
        db.query(AnalysisRecord)
        .filter(AnalysisRecord.user_id == current_user.id, AnalysisRecord.is_sample_data.is_(False))
        .order_by(AnalysisRecord.created_at.asc())
        .all()
    )
    verdict_counts = Counter(r.verdict for r in records if r.verdict)
    modality_counts = Counter(r.modality for r in records)
    strength_counts = Counter(r.evidence_strength for r in records)
    daily_counts = Counter(r.created_at.strftime("%Y-%m-%d") for r in records)
    weekly_counts = Counter(r.created_at.strftime("%Y-W%W") for r in records)
    monthly_counts = Counter(r.created_at.strftime("%Y-%m") for r in records)

    return AnalyticsResponse(
        total_analyses=len(records),
        daily_trend=[{"period": d, "count": daily_counts[d]} for d in sorted(daily_counts.keys())[-30:]],
        weekly_trend=[{"period": w, "count": weekly_counts[w]} for w in sorted(weekly_counts.keys())[-12:]],
        monthly_trend=[{"period": m, "count": monthly_counts[m]} for m in sorted(monthly_counts.keys())[-12:]],
        verdict_distribution=[
            {"name": k, "value": verdict_counts.get(k, 0)}
            for k in ["VERIFIED", "MISLEADING", "UNVERIFIED", "MIXED"]
        ],
        modality_distribution=[
            {"name": k.upper(), "value": modality_counts.get(k, 0)}
            for k in ["text", "image", "video", "audio"]
        ],
        evidence_strength_distribution=[
            {"name": k, "value": strength_counts.get(k, 0)}
            for k in ["STRONG", "MODERATE", "LIMITED", "INSUFFICIENT"]
        ],
        evaluation_note=(
            "Analytics are computed exclusively from your real stored analyses (sample records excluded). "
            "No synthetic accuracy percentage is displayed because benchmark accuracy requires a labelled evaluation dataset."
        ),
    )
