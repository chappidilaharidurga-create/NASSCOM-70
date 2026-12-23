from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import text
from sqlalchemy.orm import Session

from app.ai.registry import get_provider_health_summary
from app.core.config import get_settings
from app.db.session import get_db

router = APIRouter(tags=["health"])


@router.get("/health")
def health_check() -> dict:
    s = get_settings()
    return {
        "status": "ok",
        "service": s.APP_NAME,
        "version": s.APP_VERSION,
        "environment": s.APP_ENV,
    }


@router.get("/ready")
def readiness_check(db: Session = Depends(get_db)) -> dict:
    try:
        db.execute(text("SELECT 1"))
    except Exception as exc:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Database connectivity check failed.",
        ) from exc
    return {
        "status": "ready",
        "database": "connected",
        "providers": get_provider_health_summary(),
    }
