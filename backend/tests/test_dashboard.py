from datetime import datetime, timedelta

from fastapi import status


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


class _FakeRedis:
    def __init__(self) -> None:
        self.store: dict[str, str] = {}

    def get(self, key: str) -> str | None:
        return self.store.get(key)

    def setex(self, key: str, ttl: int, value: str) -> bool:
        self.store[key] = value
        return True

    def delete(self, key: str) -> int:
        return 1 if self.store.pop(key, None) is not None else 0


def test_dashboard_overview_returns_aggregates_and_invalidates_cache(client, monkeypatch):
    from app.core import redis as redis_module

    fake_redis = _FakeRedis()
    monkeypatch.setattr(redis_module, "get_redis_client", lambda: fake_redis)

    headers = _register_and_login(client, email="dashboard@example.com", username="dashboard_user")

    bill_response = client.post(
        "/api/v1/inbox/items",
        headers=headers,
        json={
            "title": "信用卡账单",
            "raw_content": "本月账单应还 1688 元，截止到 2026-07-25。",
            "source_type": "manual",
            "priority": "high",
        },
    )
    assert bill_response.status_code == status.HTTP_201_CREATED
    bill_item_id = bill_response.json()["data"]["id"]

    delivery_response = client.post(
        "/api/v1/inbox/items",
        headers=headers,
        json={
            "title": "快递通知",
            "raw_content": "包裹已到驿站，请尽快领取。",
            "source_type": "manual",
            "priority": "medium",
        },
    )
    assert delivery_response.status_code == status.HTTP_201_CREATED
    delivery_item_id = delivery_response.json()["data"]["id"]

    update_bill_response = client.put(
        f"/api/v1/inbox/items/{bill_item_id}",
        headers=headers,
        json={
            "item_type": "bill",
            "status": "completed",
            "summary": "招商银行信用卡账单",
            "due_at": "2026-07-25T23:59:00",
        },
    )
    assert update_bill_response.status_code == status.HTTP_200_OK

    archive_delivery_response = client.post(f"/api/v1/inbox/items/{delivery_item_id}/archive", headers=headers)
    assert archive_delivery_response.status_code == status.HTTP_200_OK

    tag_response = client.post(
        "/api/v1/tags",
        headers=headers,
        json={"name": "信用卡", "color": "#ff6600"},
    )
    assert tag_response.status_code == status.HTTP_201_CREATED
    tag_id = tag_response.json()["data"]["id"]

    attach_tag_response = client.post(
        f"/api/v1/inbox/items/{bill_item_id}/tags",
        headers=headers,
        json={"tag_ids": [tag_id]},
    )
    assert attach_tag_response.status_code == status.HTTP_200_OK

    reminder_response = client.post(
        "/api/v1/reminders",
        headers=headers,
        json={
            "item_id": bill_item_id,
            "title": "信用卡还款提醒",
            "remind_at": (datetime.now() + timedelta(days=2)).replace(microsecond=0).isoformat(),
            "due_at": (datetime.now() + timedelta(days=3)).replace(microsecond=0).isoformat(),
            "remind_type": "bill",
            "priority": "high",
            "reason": "避免逾期",
        },
    )
    assert reminder_response.status_code == status.HTTP_201_CREATED

    overview_response = client.get("/api/v1/dashboard/overview", headers=headers)
    assert overview_response.status_code == status.HTTP_200_OK
    payload = overview_response.json()["data"]

    assert payload["metrics"] == {
        "total_items": 2,
        "processing_items": 0,
        "completed_items": 1,
        "archived_items": 1,
        "upcoming_reminders": 1,
        "high_priority_items": 1,
    }
    assert any(row["item_type"] == "bill" and row["count"] == 1 for row in payload["type_distribution"])
    assert any(row["status"] == "completed" and row["count"] == 1 for row in payload["status_distribution"])
    assert any(row["status"] == "archived" and row["count"] == 1 for row in payload["status_distribution"])
    assert payload["top_tags"][0]["name"] == "信用卡"
    assert payload["top_tags"][0]["count"] == 1
    assert len(payload["recent_items"]) == 2
    assert payload["recent_items"][0]["id"] in {bill_item_id, delivery_item_id}
    assert len(payload["upcoming_reminders"]) == 1
    assert payload["upcoming_reminders"][0]["item_id"] == bill_item_id
    assert len(payload["high_priority_items"]) == 1
    assert payload["high_priority_items"][0]["id"] == bill_item_id
    assert "recent_ai_results" in payload
    assert fake_redis.get("dashboard:1") is not None

    second_bill_response = client.post(
        "/api/v1/inbox/items",
        headers=headers,
        json={
            "title": "医院预约",
            "raw_content": "7 月 8 日上午 10 点复诊。",
            "source_type": "manual",
            "priority": "medium",
        },
    )
    assert second_bill_response.status_code == status.HTTP_201_CREATED

    refreshed_overview_response = client.get("/api/v1/dashboard/overview", headers=headers)
    assert refreshed_overview_response.status_code == status.HTTP_200_OK
    refreshed_metrics = refreshed_overview_response.json()["data"]["metrics"]
    assert refreshed_metrics["total_items"] == 3
    assert refreshed_metrics["processing_items"] == 1
