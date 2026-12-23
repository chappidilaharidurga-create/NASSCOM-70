from __future__ import annotations

import asyncio

from app.core.config import get_settings

settings = get_settings()

try:
    from celery import Celery

    celery_app = Celery(
        "truthguard",
        broker=settings.REDIS_URL,
        backend=settings.REDIS_URL,
    )
    celery_app.conf.update(
        task_serializer="json",
        result_serializer="json",
        accept_content=["json"],
        timezone="UTC",
        enable_utc=True,
    )

    @celery_app.task(name="truthguard.process_video")
    def process_video_task(analysis_id: str, file_id: str, language: str = "auto") -> None:
        from app.services.analysis_service import run_video_analysis

        asyncio.run(run_video_analysis(analysis_id, file_id, language))

    @celery_app.task(name="truthguard.process_audio")
    def process_audio_task(analysis_id: str, file_id: str, language: str = "auto") -> None:
        from app.services.analysis_service import run_audio_analysis

        asyncio.run(run_audio_analysis(analysis_id, file_id, language))

except ImportError:  # pragma: no cover - optional in lightweight local mode
    celery_app = None
