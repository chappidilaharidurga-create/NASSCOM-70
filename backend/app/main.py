from __future__ import annotations

import logging
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy import select

from app.api import admin, analysis, auth, health, history, profile, reports_feedback
from app.core.config import get_settings
from app.core.exceptions import register_exception_handlers
from app.core.logging import configure_logging
from app.core.security import hash_password
from app.db.session import Base, SessionLocal, engine
from app.models.entities import User

logger = logging.getLogger("truthguard.app")


def _bootstrap_admin() -> None:
    s = get_settings()
    if not s.BOOTSTRAP_ADMIN_EMAIL or not s.BOOTSTRAP_ADMIN_PASSWORD:
        return
    db = SessionLocal()
    try:
        existing = db.scalar(select(User).where(User.email == s.BOOTSTRAP_ADMIN_EMAIL.lower().strip()))
        if not existing:
            db.add(
                User(
                    email=s.BOOTSTRAP_ADMIN_EMAIL.lower().strip(),
                    full_name=s.BOOTSTRAP_ADMIN_NAME,
                    password_hash=hash_password(s.BOOTSTRAP_ADMIN_PASSWORD),
                    role="admin",
                )
            )
            db.commit()
            logger.info("Bootstrap admin account initialized.")
    finally:
        db.close()


@asynccontextmanager
async def lifespan(_: FastAPI):
    s = get_settings()
    configure_logging("DEBUG" if s.DEBUG else "INFO")
    # Ensure tables exist in local SQLite dev/test; production uses Alembic migrations.
    if s.DATABASE_URL.startswith("sqlite"):
        Base.metadata.create_all(bind=engine)
    _bootstrap_admin()
    logger.info("%s v%s started (env=%s)", s.APP_NAME, s.APP_VERSION, s.APP_ENV)
    yield


def create_app() -> FastAPI:
    s = get_settings()
    app = FastAPI(
        title=s.APP_NAME,
        version=s.APP_VERSION,
        description="Multimodal Misinformation Detection & Evidence-Based Fact Verification Platform",
        lifespan=lifespan,
        docs_url="/api/docs",
        redoc_url="/api/redoc",
        openapi_url="/api/openapi.json",
    )

    app.add_middleware(
        CORSMiddleware,
        allow_origins=s.cors_origins_list,
        allow_credentials=True,
        allow_methods=["GET", "POST", "PUT", "PATCH", "DELETE", "OPTIONS"],
        allow_headers=["Authorization", "Content-Type"],
    )

    @app.middleware("http")
    async def security_headers(request, call_next):
        response = await call_next(request)
        response.headers["X-Content-Type-Options"] = "nosniff"
        response.headers["X-Frame-Options"] = "DENY"
        response.headers["Referrer-Policy"] = "strict-origin-when-cross-origin"
        return response

    register_exception_handlers(app)

    prefix = s.API_PREFIX
    app.include_router(health.router, prefix=prefix)
    app.include_router(auth.router, prefix=prefix)
    app.include_router(analysis.router, prefix=prefix)
    app.include_router(history.router, prefix=prefix)
    app.include_router(reports_feedback.router, prefix=prefix)
    app.include_router(profile.router, prefix=prefix)
    app.include_router(admin.router, prefix=prefix)

    return app


app = create_app()
