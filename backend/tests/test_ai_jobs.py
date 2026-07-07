import json

import pytest
from fastapi import status

from app.ai.providers.base import LLMChatJSONResult
from app.core.config import get_settings


def _register_and_login(client, *, email: str, username: str, password: str = "StrongPass123") -> dict[str, str]:
    register_response = client.post(
        "/api/v1/auth/register",
        json={
            "email": email,
            "username": username,
            "password": password,
        },
    )
    assert register_response.status_code == status.HTTP_201_CREATED

    login_response = client.post(
        "/api/v1/auth/login",
        json={"email": email, "password": password},
    )
    assert login_response.status_code == status.HTTP_200_OK
    token = login_response.json()["data"]["access_token"]
    return {"Authorization": f"Bearer {token}"}


class _FakeProvider:
    provider_name = "fake"
    model_name = "fake-model"

    def __init__(self):
        self._responses = [
            {
                "content": json.dumps({"item_type": "bill"}),
                "usage": {"input_tokens": 10, "output_tokens": 5},
            },
            {
                "content": json.dumps(
                    {
                        "item_type": "bill",
                        "summary": "信用卡账单待还款",
                        "priority": "high",
                        "entities": {
                            "amount": "520.00",
                            "currency": "CNY",
                            "merchant": "招商银行",
                            "order_no": None,
                            "tracking_no": None,
                            "document_name": None,
                            "person_name": None,
                            "phone": None,
                            "address": None,
                            "occurred_at": "2026-07-01",
                            "due_at": "2026-07-20 22:00:00",
                        },
                        "reminder": {
                            "should_remind": True,
                            "remind_at": "2026-07-18 09:00:00",
                            "reason": "账单即将到期",
                        },
                        "tags": ["账单", "信用卡"],
                        "risk_level": "medium",
                        "risk_reason": "存在逾期风险",
                    }
                ),
                "usage": {"input_tokens": 30, "output_tokens": 40},
            },
        ]

    def chat_json(self, prompt: str) -> LLMChatJSONResult:
        if not self._responses:
            raise AssertionError(f"unexpected extra prompt: {prompt}")
        response = self._responses.pop(0)
        usage = response.get("usage", {})
        return LLMChatJSONResult(
            content=response["content"],
            input_tokens=usage.get("input_tokens", 0),
            output_tokens=usage.get("output_tokens", 0),
            raw_response=response,
        )


def test_analyze_async_endpoint_creates_job_and_enqueues_task(client, monkeypatch):
    headers = _register_and_login(client, email="async-owner@example.com", username="async_owner")
    monkeypatch.setattr(get_settings(), "async_tasks_enabled", True)

    create_response = client.post(
        "/api/v1/inbox/items",
        headers=headers,
        json={
            "title": "信用卡账单",
            "raw_content": "请于 2026-07-20 前还款 520 元。",
            "source_type": "manual",
        },
    )
    item_id = create_response.json()["data"]["id"]

    captured = {}

    class _FakeAsyncResult:
        id = "celery-task-123"

    def fake_delay(job_id: int) -> _FakeAsyncResult:
        captured["job_id"] = job_id
        return _FakeAsyncResult()

    monkeypatch.setattr("app.api.v1.endpoints.ai_analysis.analyze_inbox_item_task.delay", fake_delay)

    response = client.post(f"/api/v1/ai/items/{item_id}/analyze-async", headers=headers)

    assert response.status_code == status.HTTP_202_ACCEPTED
    payload = response.json()["data"]
    assert payload["job_type"] == "analyze"
    assert payload["status"] == "pending"
    assert payload["task_id"] == "celery-task-123"
    assert captured["job_id"] == payload["id"]

    list_response = client.get("/api/v1/ai/jobs", headers=headers)
    assert list_response.status_code == status.HTTP_200_OK
    jobs = list_response.json()["data"]
    assert len(jobs) == 1
    assert jobs[0]["id"] == payload["id"]


def test_analyze_async_endpoint_returns_clear_error_when_async_disabled(client):
    headers = _register_and_login(client, email="async-disabled@example.com", username="async_disabled")

    create_response = client.post(
        "/api/v1/inbox/items",
        headers=headers,
        json={
            "title": "信用卡账单",
            "raw_content": "请于 2026-07-20 前还款 520 元。",
            "source_type": "manual",
        },
    )
    item_id = create_response.json()["data"]["id"]

    response = client.post(f"/api/v1/ai/items/{item_id}/analyze-async", headers=headers)

    assert response.status_code == status.HTTP_400_BAD_REQUEST
    assert "disabled" in response.json()["detail"].lower()

    list_response = client.get("/api/v1/ai/jobs", headers=headers)
    assert list_response.status_code == status.HTTP_200_OK
    assert list_response.json()["data"] == []


def test_analyze_task_updates_job_and_item_on_success(client, monkeypatch):
    headers = _register_and_login(client, email="job-success@example.com", username="job_success")

    create_response = client.post(
        "/api/v1/inbox/items",
        headers=headers,
        json={
            "title": "信用卡账单",
            "raw_content": "请于 2026-07-20 前还款 520 元。",
            "source_type": "manual",
        },
    )
    item_id = create_response.json()["data"]["id"]

    from app.services.ai_analysis_service import AIAnalysisService
    from app.services.ai_job_service import AIJobService
    import app.tasks.ai_tasks as ai_tasks_module

    monkeypatch.setattr(ai_tasks_module, "SessionLocal", client.app.state.testing_session_local)

    monkeypatch.setattr(AIAnalysisService, "_build_provider", lambda self: _FakeProvider())

    db = client.app.state.testing_session_local()
    try:
        job = AIJobService(db).create_job(user_id=1, item_id=item_id, job_type="analyze", task_id="celery-task-456")
        job_id = job.id
    finally:
        db.close()

    ai_tasks_module.analyze_inbox_item_task(job_id)

    job_response = client.get(f"/api/v1/ai/jobs/{job_id}", headers=headers)
    assert job_response.status_code == status.HTTP_200_OK
    job_payload = job_response.json()["data"]
    assert job_payload["status"] == "success"
    assert job_payload["started_at"] is not None
    assert job_payload["finished_at"] is not None

    item_response = client.get(f"/api/v1/inbox/items/{item_id}", headers=headers)
    assert item_response.status_code == status.HTTP_200_OK
    assert item_response.json()["data"]["status"] == "completed"

    ai_result_response = client.get(f"/api/v1/ai/items/{item_id}/result", headers=headers)
    assert ai_result_response.status_code == status.HTTP_200_OK
    assert ai_result_response.json()["data"]["provider"] == "fake"


def test_analyze_task_marks_job_failed_on_error(client, monkeypatch):
    headers = _register_and_login(client, email="job-failed@example.com", username="job_failed")

    create_response = client.post(
        "/api/v1/inbox/items",
        headers=headers,
        json={
            "title": "待分析任务",
            "raw_content": "请执行失败用例。",
            "source_type": "manual",
        },
    )
    item_id = create_response.json()["data"]["id"]

    from app.services.ai_job_service import AIJobService
    import app.tasks.ai_tasks as ai_tasks_module

    monkeypatch.setattr(ai_tasks_module, "SessionLocal", client.app.state.testing_session_local)

    db = client.app.state.testing_session_local()
    try:
        job = AIJobService(db).create_job(user_id=1, item_id=item_id, job_type="analyze", task_id="celery-task-789")
        job_id = job.id
    finally:
        db.close()

    with pytest.raises(Exception):
        ai_tasks_module.analyze_inbox_item_task(job_id)

    job_response = client.get(f"/api/v1/ai/jobs/{job_id}", headers=headers)
    assert job_response.status_code == status.HTTP_200_OK
    job_payload = job_response.json()["data"]
    assert job_payload["status"] == "failed"
    assert job_payload["error_message"]
