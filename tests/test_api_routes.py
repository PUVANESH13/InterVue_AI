"""API route smoke tests using FastAPI TestClient."""

from fastapi.testclient import TestClient

from backend.main import app

client = TestClient(app)


def test_health_endpoint():
    response = client.get("/health")
    assert response.status_code == 200
    body = response.json()
    assert body["status"] == "ok"
    assert "supabase_configured" in body["services"]
    assert "groq_configured" in body["services"]
    assert "beyond_presence_configured" in body["services"]


def test_avatar_status_endpoint_does_not_leak_secrets():
    response = client.get("/api/v1/avatar/status")
    assert response.status_code == 200
    body = response.json()
    assert body["provider"] == "beyond_presence"
    assert "api_key" not in body


def test_demo_endpoint_returns_synthetic_isolated_data():
    response = client.post("/api/v1/demo")
    assert response.status_code == 200
    body = response.json()
    assert body["is_demo"] is True
    assert body["report"]["is_demo"] is True
    assert body["report"]["grade"] == "A"
    assert len(body["sample_questions"]) >= 5


def test_protected_route_blocks_unauthenticated_requests():
    response = client.get("/api/v1/interviews")
    # 503 if Supabase env not configured in test env, 401 if configured without bearer token
    assert response.status_code in {401, 503}
