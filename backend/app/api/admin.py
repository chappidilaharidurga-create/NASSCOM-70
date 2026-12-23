from __future__ import annotations

from collections import Counter

from fastapi import APIRouter, Depends
from sqlalchemy import desc
from sqlalchemy.orm import Session

from app.ai.registry import get_provider_health_summary
from app.core.security import require_admin
from app.db.session import get_db
from app.models.entities import AnalysisRecord, BackgroundJob, Feedback, User

router = APIRouter(prefix="/admin", tags=["admin"])


@router.get("/overview")
def admin_overview(
    _: User = Depends(require_admin),
    db: Session = Depends(get_db),
) -> dict:
    users = db.query(User).order_by(desc(User.created_at)).limit(50).all()
    total_users = db.query(User).count()
    total_analyses = db.query(AnalysisRecord).filter(AnalysisRecord.is_sample_data.is_(False)).count()
    statuses = Counter(
        r.status
        for r in db.query(AnalysisRecord.status).filter(AnalysisRecord.is_sample_data.is_(False)).all()
    )
    failed_jobs = db.query(BackgroundJob).filter(BackgroundJob.status == "FAILED").count()
    feedback_items = db.query(Feedback).order_by(desc(Feedback.created_at)).limit(20).all()

    return {
        "metrics": {
            "total_users": total_users,
            "total_analyses": total_analyses,
            "failed_analyses": statuses.get("FAILED", 0),
            "processing_analyses": statuses.get("PROCESSING", 0) + statuses.get("PENDING", 0),
            "failed_jobs": failed_jobs,
            "total_feedback": db.query(Feedback).count(),
        },
        "providers": get_provider_health_summary(),
        "recent_feedback": [
            {
                "id": f.id,
                "analysis_id": f.analysis_id,
                "helpful": f.helpful,
                "comment": f.comment,
                "created_at": f.created_at.isoformat(),
            }
            for f in feedback_items
        ],
        "users": [
            {
                "id": u.id,
                "email": u.email,
                "full_name": u.full_name,
                "role": u.role,
                "is_active": u.is_active,
                "created_at": u.created_at.isoformat(),
            }
            for u in users
        ],
        "privacy_policy_note": (
            "Admin overview exposes aggregate operational metrics and account metadata only. "
            "Private user analysis content is not exposed in this view."
        ),
    }
