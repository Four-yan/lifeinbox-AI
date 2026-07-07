import json
from datetime import datetime, timedelta

from fastapi import status

from app.ai.providers.base import LLMChatJSONResult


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


class _FakeReminderProvider:
    provider_name = "fake"
    model_name = "fake-model"

    def __init__(self):
        self._responses = [
            {
                "content": json.dumps({"item_type": "appointment"}),
                "usage": {"input_tokens": 8, "output_tokens": 4},
            },
            {
                "content": json.dumps(
                    {
                        "item_type": "appointment",
                        "summary": "医院预约提醒",
                        "priority": "high",
                        "entities": {
                            "amount": None,
                            "currency": None,
                            "merchant": None,
                            "order_no": None,
                            "tracking_no": None,
                            "document_name": None,
                            "person_name": "张三",
                            "phone": None,
                            "address": "中山医院",
                            "occurred_at": "2026-07-09 09:30:00",
                            "due_at": "2026-07-09 09:30:00",
                        },
                        "reminder": {
                            "should_remind": True,
                            "remind_at": "2026-07-09 08:30:00",
                            "reason": "请提前到院签到",
                        },
                        "tags": ["预约", "医院"],
                        "risk_level": "low",
                        "risk_reason": "错过预约会影响就诊",
                    }
                ),
                "usage": {"input_tokens": 28, "output_tokens": 36},
            },
        ]

    def chat_json(self, prompt: str) -> LLMChatJSONResult:
        response = self._responses.pop(0)
        usage = response.get("usage", {})
        return LLMChatJSONResult(
            content=response["content"],
            input_tokens=usage.get("input_tokens", 0),
            output_tokens=usage.get("output_tokens", 0),
            raw_response=response,
        )


def test_user_can_crud_filter_and_complete_reminders(client):
    headers = _register_and_login(client, email="reminders@example.com", username="reminder_user")

    item_response = client.post(
        "/api/v1/inbox/items",
        headers=headers,
        json={
            "title": "水费账单",
            "raw_content": "请按时缴费",
            "source_type": "manual",
        },
    )
    item_id = item_response.json()["data"]["id"]

    create_response = client.post(
        "/api/v1/reminders",
        headers=headers,
        json={
            "item_id": item_id,
            "title": "缴纳水费",
            "remind_at": "2026-07-10T09:00:00",
            "due_at": "2026-07-12T23:59:00",
            "remind_type": "bill",
            "priority": "high",
            "reason": "避免逾期",
        },
    )
    assert create_response.status_code == status.HTTP_201_CREATED
    reminder_id = create_response.json()["data"]["id"]

    list_response = client.get(
        "/api/v1/reminders",
        headers=headers,
        params={"status": "pending", "remind_type": "bill", "priority": "high", "page": 1, "page_size": 10},
    )
    assert list_response.status_code == status.HTTP_200_OK
    payload = list_response.json()["data"]
    assert payload["total"] == 1
    assert payload["items"][0]["id"] == reminder_id

    done_response = client.put(f"/api/v1/reminders/{reminder_id}/done", headers=headers)
    assert done_response.status_code == status.HTTP_200_OK
    assert done_response.json()["data"]["status"] == "done"

    ignore_response = client.put(f"/api/v1/reminders/{reminder_id}/ignore", headers=headers)
    assert ignore_response.status_code == status.HTTP_200_OK
    assert ignore_response.json()["data"]["status"] == "ignored"

    delete_response = client.delete(f"/api/v1/reminders/{reminder_id}", headers=headers)
    assert delete_response.status_code == status.HTTP_200_OK


def test_ai_analysis_auto_creates_reminder_and_upcoming_endpoint(client, monkeypatch):
    from app.services.ai_analysis_service import AIAnalysisService

    headers = _register_and_login(client, email="ai-reminder@example.com", username="ai_reminder")

    item_response = client.post(
        "/api/v1/inbox/items",
        headers=headers,
        json={
            "title": "医院预约",
            "raw_content": "您已预约 2026-07-09 09:30 就诊，请提前到院签到。",
            "source_type": "manual",
        },
    )
    item_id = item_response.json()["data"]["id"]

    monkeypatch.setattr(AIAnalysisService, "_build_provider", lambda self: _FakeReminderProvider())

    analyze_response = client.post(f"/api/v1/ai/items/{item_id}/analyze", headers=headers)
    assert analyze_response.status_code == status.HTTP_200_OK

    reminder_list_response = client.get("/api/v1/reminders", headers=headers)
    assert reminder_list_response.status_code == status.HTTP_200_OK
    reminder_payload = reminder_list_response.json()["data"]
    assert reminder_payload["total"] == 1
    assert reminder_payload["items"][0]["remind_type"] == "appointment"
    assert reminder_payload["items"][0]["reason"] == "请提前到院签到"

    upcoming_response = client.get("/api/v1/reminders/upcoming", headers=headers, params={"days": 365})
    assert upcoming_response.status_code == status.HTTP_200_OK
    upcoming_items = upcoming_response.json()["data"]
    assert len(upcoming_items) == 1
    assert upcoming_items[0]["item_id"] == item_id


def test_scan_expired_reminders_marks_pending_records_expired(client, monkeypatch):
    headers = _register_and_login(client, email="expired@example.com", username="expired_user")

    item_response = client.post(
        "/api/v1/inbox/items",
        headers=headers,
        json={
            "title": "证件到期",
            "raw_content": "证件即将过期",
            "source_type": "manual",
        },
    )
    item_id = item_response.json()["data"]["id"]

    expired_due_at = (datetime.now() - timedelta(days=2)).replace(microsecond=0)
    create_response = client.post(
        "/api/v1/reminders",
        headers=headers,
        json={
            "item_id": item_id,
            "title": "办理证件续期",
            "remind_at": (expired_due_at - timedelta(hours=1)).isoformat(),
            "due_at": expired_due_at.isoformat(),
            "remind_type": "document",
            "priority": "medium",
            "reason": "证件已到期",
        },
    )
    reminder_id = create_response.json()["data"]["id"]

    import app.tasks.ai_tasks as ai_tasks_module

    monkeypatch.setattr(ai_tasks_module, "SessionLocal", client.app.state.testing_session_local)

    result = ai_tasks_module.scan_reminders_task()
    assert result["status"] == "success"
    assert result["updated"] >= 1

    list_response = client.get("/api/v1/reminders", headers=headers, params={"status": "expired"})
    assert list_response.status_code == status.HTTP_200_OK
    payload = list_response.json()["data"]
    assert payload["total"] == 1
    assert payload["items"][0]["id"] == reminder_id
