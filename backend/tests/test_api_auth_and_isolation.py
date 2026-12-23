"""API integration tests: auth, ownership isolation, unavailable providers, RBAC."""
from __future__ import annotations

import io


def _register_and_login(client, email: str, name: str = "Test Analyst"):
    resp = client.post(
        "/api/auth/register",
        json={"email": email, "full_name": name, "password": "StrongPassword123!"},
    )
    assert resp.status_code == 201, resp.text
    return resp.json()["user"]


def test_health_and_readiness(client):
    assert client.get("/api/health").status_code == 200
    ready = client.get("/api/ready")
    assert ready.status_code == 200
    assert ready.json()["database"] == "connected"


def test_text_analysis_without_search_provider_returns_unverified(client):
    _register_and_login(client, "alice@example.com", "Alice")
    res = client.post(
        "/api/analyze/text",
        json={
            "title": "Test Claim",
            "text": "The Earth orbits the Sun once every 365.25 days.",
            "language": "en",
        },
    )
    assert res.status_code == 201, res.text
    data = res.json()
    assert data["verdict"] == "UNVERIFIED"
    assert data["model_confidence"] is None
    assert data["evidence_strength"] == "INSUFFICIENT"
    statuses = {r["service_name"]: r["status"] for r in data["service_runs"]}
    assert statuses["Evidence Retrieval"] == "UNAVAILABLE"


def test_user_isolation_prevents_cross_user_access(client):
    _register_and_login(client, "user1@example.com", "User One")
    created = client.post(
        "/api/analyze/text",
        json={"text": "Private investigation text submitted by user one."},
    )
    assert created.status_code == 201
    record_id = created.json()["id"]

    # Sign out and sign in as second user
    client.post("/api/auth/logout")
    _register_and_login(client, "user2@example.com", "User Two")

    # Cannot read or delete User One's record
    assert client.get(f"/api/history/{record_id}").status_code == 404
    assert client.delete(f"/api/history/{record_id}").status_code == 404


def test_admin_endpoint_blocks_regular_user(client):
    _register_and_login(client, "regular@example.com", "Regular User")
    resp = client.get("/api/admin/overview")
    assert resp.status_code == 403


def test_upload_rejects_disguised_non_image_file(client):
    _register_and_login(client, "uploader@example.com", "Uploader")
    fake_png = io.BytesIO(b"not actually a png file at all")
    resp = client.post(
        "/api/analyze/image",
        files={"file": ("evil.png", fake_png, "image/png")},
    )
    assert resp.status_code == 400
    assert "signature" in resp.json()["error"]["message"].lower()
