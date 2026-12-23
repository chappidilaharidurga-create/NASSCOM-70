from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException, status
from fastapi.responses import FileResponse
from sqlalchemy.orm import Session, joinedload

from app.core.security import get_current_user
from app.db.session import get_db
from app.models.entities import AnalysisRecord, ExtractedClaim, Feedback, GeneratedReport, User
from app.reports.pdf_generator import generate_analysis_pdf
from app.schemas.analysis import FeedbackRequest, FeedbackResponse

router = APIRouter(tags=["reports-feedback"])


@router.post("/feedback", response_model=FeedbackResponse, status_code=status.HTTP_201_CREATED)
def submit_feedback(
    payload: FeedbackRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> FeedbackResponse:
    record = (
        db.query(AnalysisRecord)
        .filter(AnalysisRecord.id == payload.analysis_id, AnalysisRecord.user_id == current_user.id)
        .first()
    )
    if not record:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Analysis record not found.")

    fb = Feedback(
        analysis_id=record.id,
        user_id=current_user.id,
        helpful=payload.helpful,
        comment=payload.comment.strip() if payload.comment else None,
    )
    db.add(fb)
    db.commit()
    db.refresh(fb)
    return FeedbackResponse.model_validate(fb)


@router.get("/reports/{analysis_id}")
def download_pdf_report(
    analysis_id: str,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> FileResponse:
    record = (
        db.query(AnalysisRecord)
        .options(
            joinedload(AnalysisRecord.service_runs),
            joinedload(AnalysisRecord.claims).joinedload(ExtractedClaim.verification),
            joinedload(AnalysisRecord.claims).joinedload(ExtractedClaim.evidence_sources),
        )
        .filter(AnalysisRecord.id == analysis_id, AnalysisRecord.user_id == current_user.id)
        .first()
    )
    if not record:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Analysis record not found.")

    storage_key, path, size_bytes = generate_analysis_pdf(record)
    db.add(
        GeneratedReport(
            analysis_id=record.id,
            user_id=current_user.id,
            storage_key=storage_key,
            file_size_bytes=size_bytes,
        )
    )
    db.commit()

    return FileResponse(
        path=str(path),
        media_type="application/pdf",
        filename=f"truthguard-report-{record.id[:8]}.pdf",
    )
