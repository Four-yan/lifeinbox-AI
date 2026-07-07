import json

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


class _FakeTagProvider:
    provider_name = "fake"
    model_name = "fake-model"

    def __init__(self):
        self._responses = [
            {
                "content": json.dumps({"item_type": "subscription"}),
                "usage": {"input_tokens": 10, "output_tokens": 4},
            },
            {
                "content": json.dumps(
                    {
                        "item_type": "subscription",
                        "summary": "会员订阅续费提醒",
                        "priority": "medium",
                        "entities": {
                            "amount": "15.00",
                            "currency": "CNY",
                            "merchant": "Apple Music",
                            "order_no": None,
                            "tracking_no": None,
                            "document_name": None,
                            "person_name": None,
                            "phone": None,
                            "address": None,
                            "occurred_at": "2026-07-10 09:00:00",
                            "due_at": "2026-07-12 00:00:00",
                        },
                        "reminder": {
                            "should_remind": True,
                            "remind_at": "2026-07-11 09:00:00",
                            "reason": "即将自动续费",
                        },
                        "tags": ["会员订阅", "Apple Music"],
                        "risk_level": "low",
                        "risk_reason": "可能产生自动扣费",
                    }
                ),
                "usage": {"input_tokens": 30, "output_tokens": 50},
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


def test_user_can_crud_tags_and_attach_detach_to_item(client):
    headers = _register_and_login(client, email="tags@example.com", username="tag_user")

    item_response = client.post(
        "/api/v1/inbox/items",
        headers=headers,
        json={
            "title": "Electricity Bill",
            "raw_content": "Pay before 2026-07-20",
            "source_type": "manual",
        },
    )
    item_id = item_response.json()["data"]["id"]

    create_response = client.post(
        "/api/v1/tags",
        headers=headers,
        json={"name": "水电费", "color": "#409EFF"},
    )
    assert create_response.status_code == status.HTTP_201_CREATED
    tag_id = create_response.json()["data"]["id"]

    duplicate_response = client.post(
        "/api/v1/tags",
        headers=headers,
        json={"name": "水电费", "color": "#67C23A"},
    )
    assert duplicate_response.status_code == status.HTTP_400_BAD_REQUEST

    update_response = client.put(
        f"/api/v1/tags/{tag_id}",
        headers=headers,
        json={"name": "生活缴费", "color": "#67C23A"},
    )
    assert update_response.status_code == status.HTTP_200_OK
    assert update_response.json()["data"]["name"] == "生活缴费"

    attach_response = client.post(
        f"/api/v1/inbox/items/{item_id}/tags",
        headers=headers,
        json={"tag_ids": [tag_id]},
    )
    assert attach_response.status_code == status.HTTP_200_OK
    assert len(attach_response.json()["data"]) == 1

    list_response = client.get("/api/v1/tags", headers=headers)
    assert list_response.status_code == status.HTTP_200_OK
    assert list_response.json()["data"][0]["name"] == "生活缴费"

    detach_response = client.delete(f"/api/v1/inbox/items/{item_id}/tags/{tag_id}", headers=headers)
    assert detach_response.status_code == status.HTTP_200_OK

    delete_response = client.delete(f"/api/v1/tags/{tag_id}", headers=headers)
    assert delete_response.status_code == status.HTTP_200_OK


def test_ai_analysis_syncs_tags_and_item_list_supports_tag_filter(client, monkeypatch):
    from app.services.ai_analysis_service import AIAnalysisService

    headers = _register_and_login(client, email="ai-tags@example.com", username="ai_tag_user")

    item_response = client.post(
        "/api/v1/inbox/items",
        headers=headers,
        json={
            "title": "Apple Music Subscription",
            "raw_content": "Apple Music will renew on 2026-07-12 for 15 CNY.",
            "source_type": "manual",
        },
    )
    item_id = item_response.json()["data"]["id"]

    monkeypatch.setattr(AIAnalysisService, "_build_provider", lambda self: _FakeTagProvider())

    analyze_response = client.post(f"/api/v1/ai/items/{item_id}/analyze", headers=headers)
    assert analyze_response.status_code == status.HTTP_200_OK

    tags_response = client.get("/api/v1/tags", headers=headers)
    assert tags_response.status_code == status.HTTP_200_OK
    tags = tags_response.json()["data"]
    assert len(tags) == 2
    tag_id = tags[0]["id"]

    filtered_response = client.get("/api/v1/inbox/items", headers=headers, params={"tag_id": tag_id})
    assert filtered_response.status_code == status.HTTP_200_OK
    payload = filtered_response.json()["data"]
    assert payload["total"] == 1
    assert payload["items"][0]["id"] == item_id
    assert len(payload["items"][0]["tags"]) == 2

    archive_response = client.post(f"/api/v1/inbox/items/{item_id}/archive", headers=headers)
    assert archive_response.status_code == status.HTTP_200_OK

    archived_filtered_response = client.get(
        "/api/v1/inbox/items",
        headers=headers,
        params={"tag_id": tag_id, "status": "archived"},
    )
    assert archived_filtered_response.status_code == status.HTTP_200_OK
    assert archived_filtered_response.json()["data"]["total"] == 1


def test_tag_statistics_returns_item_counts(client):
    headers = _register_and_login(client, email="tag-stats@example.com", username="tag_stats_user")

    first_item = client.post(
        "/api/v1/inbox/items",
        headers=headers,
        json={"title": "Passport", "raw_content": "Renew passport", "source_type": "manual"},
    ).json()["data"]["id"]
    second_item = client.post(
        "/api/v1/inbox/items",
        headers=headers,
        json={"title": "Contract", "raw_content": "Review contract", "source_type": "manual"},
    ).json()["data"]["id"]

    tag_one = client.post("/api/v1/tags", headers=headers, json={"name": "证件", "color": "#E6A23C"}).json()["data"]["id"]
    tag_two = client.post("/api/v1/tags", headers=headers, json={"name": "合同", "color": "#F56C6C"}).json()["data"]["id"]

    client.post(f"/api/v1/inbox/items/{first_item}/tags", headers=headers, json={"tag_ids": [tag_one]})
    client.post(f"/api/v1/inbox/items/{second_item}/tags", headers=headers, json={"tag_ids": [tag_two]})

    stats_response = client.get("/api/v1/tags/statistics", headers=headers)
    assert stats_response.status_code == status.HTTP_200_OK
    stats = stats_response.json()["data"]
    assert len(stats) == 2
    assert {entry["name"] for entry in stats} == {"证件", "合同"}
    assert all(entry["item_count"] == 1 for entry in stats)
