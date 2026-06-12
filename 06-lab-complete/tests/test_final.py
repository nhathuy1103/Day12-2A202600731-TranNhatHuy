import os
import sys
import uuid
from pathlib import Path

os.environ["AGENT_API_KEY"] = "test-secret"
os.environ["RATE_LIMIT_PER_MINUTE"] = "3"
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from fastapi.testclient import TestClient

from app.main import app
from app.config import settings
from app.cost_guard import _key as budget_key
from app.storage import _redis, redis_available


def test_health_and_authentication():
    with TestClient(app) as client:
        assert client.get("/health").status_code == 200
        assert client.get("/ready").status_code == 200
        assert client.post("/ask", json={"question": "Hello"}).status_code == 401


def test_ask_and_history():
    headers = {"X-API-Key": "test-secret"}
    user_id = f"history-{uuid.uuid4().hex}"
    with TestClient(app) as client:
        response = client.post(
            "/ask",
            headers=headers,
            json={"user_id": user_id, "question": "What is Docker?"},
        )
        assert response.status_code == 200
        assert response.json()["history_count"] == 2
        history = client.get(f"/history/{user_id}", headers=headers)
        assert len(history.json()["messages"]) == 2


def test_rate_limit():
    headers = {"X-API-Key": "test-secret"}
    user_id = f"limited-{uuid.uuid4().hex}"
    with TestClient(app) as client:
        statuses = [
            client.post(
                "/ask",
                headers=headers,
                json={"user_id": user_id, "question": "test"},
            ).status_code
            for _ in range(4)
        ]
    assert statuses == [200, 200, 200, 429]


def test_cost_guard_and_validation():
    headers = {"X-API-Key": "test-secret"}
    user_id = f"budget-{uuid.uuid4().hex}"
    old_budget = settings.monthly_budget_usd
    old_cost = settings.estimated_request_cost_usd
    settings.monthly_budget_usd = 0.01
    settings.estimated_request_cost_usd = 0.01
    try:
        with TestClient(app) as client:
            invalid = client.post("/ask", headers=headers, json={"user_id": user_id})
            first = client.post(
                "/ask",
                headers=headers,
                json={"user_id": user_id, "question": "first"},
            )
            blocked = client.post(
                "/ask",
                headers=headers,
                json={"user_id": user_id, "question": "second"},
            )
        assert invalid.status_code == 422
        assert first.status_code == 200
        assert blocked.status_code == 402
    finally:
        if redis_available():
            _redis.delete(budget_key(user_id))
        settings.monthly_budget_usd = old_budget
        settings.estimated_request_cost_usd = old_cost
