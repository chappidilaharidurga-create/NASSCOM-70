from __future__ import annotations

import os
import pytest
from fastapi.testclient import TestClient

os.environ["APP_ENV"] = "test"
os.environ["DATABASE_URL"] = "sqlite:///./test_truthguard.db"
os.environ["SECRET_KEY"] = "test-secret-key-not-for-production-use-1234567890"
os.environ["SEARCH_PROVIDER"] = "none"
os.environ["LLM_PROVIDER"] = "none"

from app.core.rate_limit import rate_limiter
from app.db.session import Base, engine
from app.main import app


@pytest.fixture(autouse=True)
def clean_db():
    Base.metadata.drop_all(bind=engine)
    Base.metadata.create_all(bind=engine)
    rate_limiter.reset()
    yield
    Base.metadata.drop_all(bind=engine)


@pytest.fixture
def client():
    with TestClient(app) as test_client:
        yield test_client
