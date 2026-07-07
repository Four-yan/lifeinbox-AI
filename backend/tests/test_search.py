import json

from fastapi import status

from app.ai.providers.base import LLMChatJSONResult


def _register_and_login(client, *, email: str, username: str, password: str = "StrongPass123") -> dict[str, str]:
    register_response = client.post(
        "/api/v1/auth/register",
        json={"email": email, "username": username, "password": password},
    )
    assert register_response.status_code == status.HTTP_201_CREATED

    login_response = client.post(
        "/api/v1/auth/login",
        json={"email": email, "password": password},
    )
    assert login_response.status_code == status.HTTP_200_OK
    token = login_response.json()["data"]["access_token"]
    return {"Authorization": f"Bearer {token}"}


class _SearchAwareProvider:
    provider_name = "fake"
    model_name = "fake-model"

    def chat_json(self, prompt: str) -> LLMChatJSONResult:
        prompt_lower = prompt.lower()
        if '"item_type"' in prompt and "原始内容" in prompt and "目标 json 结构" not in prompt_lower:
            if "passport" in prompt_lower or "身份证" in prompt:
                content = json.dumps({"item_type": "document"})
            elif "apple music" in prompt_lower:
                content = json.dumps({"item_type": "subscription"})
            else:
                content = json.dumps({"item_type": "other"})
        else:
            if "passport" in prompt_lower or "身份证" in prompt:
                content = json.dumps(
                    {
                        "item_type": "document",
                        "summary": "身份证将于 2026-09-01 到期",
                        "priority": "high",
                        "entities": {
                            "document_name": "居民身份证",
                            "due_at": "2026-09-01 00:00:00",
                        },
                        "reminder": {
                            "should_remind": True,
                            "remind_at": "2026-08-25 09:00:00",
                            "reason": "证件即将到期",
                        },
                        "tags": ["证件", "身份证"],
                        "risk_level": "medium",
                        "risk_reason": "可能影响出行和办事",
                    }
                )
            elif "apple music" in prompt_lower:
                content = json.dumps(
                    {
                        "item_type": "subscription",
                        "summary": "Apple Music 将于 2026-07-12 自动续费",
                        "priority": "medium",
                        "entities": {
                            "merchant": "Apple Music",
                            "amount": "15",
                            "currency": "CNY",
                            "due_at": "2026-07-12 00:00:00",
                        },
                        "reminder": {
                            "should_remind": True,
                            "remind_at": "2026-07-11 09:00:00",
                            "reason": "订阅即将扣费",
                        },
                        "tags": ["会员订阅", "Apple Music"],
                        "risk_level": "low",
                        "risk_reason": "会自动扣费",
                    }
                )
            else:
                content = json.dumps(
                    {
                        "item_type": "other",
                        "summary": "一般生活事务",
                        "priority": "low",
                        "entities": {},
                        "reminder": {"should_remind": False, "remind_at": None, "reason": ""},
                        "tags": [],
                        "risk_level": "none",
                        "risk_reason": "",
                    }
                )
        return LLMChatJSONResult(content=content, input_tokens=10, output_tokens=20, raw_response={"content": content})


def test_ai_analysis_indexes_items_and_semantic_search_is_user_scoped(client, monkeypatch):
    from app.services.ai_analysis_service import AIAnalysisService

    owner_headers = _register_and_login(client, email="search-owner@example.com", username="search_owner")
    other_headers = _register_and_login(client, email="search-other@example.com", username="search_other")

    monkeypatch.setattr(AIAnalysisService, "_build_provider", lambda self: _SearchAwareProvider())

    owner_item = client.post(
        "/api/v1/inbox/items",
        headers=owner_headers,
        json={
            "title": "身份证到期提醒",
            "raw_content": "我的身份证将于 2026-09-01 到期。",
            "source_type": "manual",
        },
    ).json()["data"]["id"]
    client.post(f"/api/v1/ai/items/{owner_item}/analyze", headers=owner_headers)

    other_item = client.post(
        "/api/v1/inbox/items",
        headers=other_headers,
        json={
            "title": "Passport Renewal",
            "raw_content": "Passport expires on 2026-10-01.",
            "source_type": "manual",
        },
    ).json()["data"]["id"]
    client.post(f"/api/v1/ai/items/{other_item}/analyze", headers=other_headers)

    response = client.post(
        "/api/v1/search/semantic",
        headers=owner_headers,
        json={"query": "我的身份证什么时候到期？", "top_k": 3},
    )

    assert response.status_code == status.HTTP_200_OK
    payload = response.json()["data"]
    assert len(payload) >= 1
    assert payload[0]["item_id"] == owner_item
    assert all(source["item_id"] != other_item for source in payload)


def test_rag_ask_returns_not_found_when_user_has_no_matching_records(client):
    headers = _register_and_login(client, email="search-empty@example.com", username="search_empty")

    response = client.post(
        "/api/v1/search/ask",
        headers=headers,
        json={"question": "我有哪些房贷要还？", "top_k": 5},
    )

    assert response.status_code == status.HTTP_200_OK
    payload = response.json()["data"]
    assert payload["answer"] == "未在你的生活事务记录中找到相关信息"
    assert payload["sources"] == []


def test_rebuild_index_recreates_searchable_documents(client):
    headers = _register_and_login(client, email="search-rebuild@example.com", username="search_rebuild")

    item_id = client.post(
        "/api/v1/inbox/items",
        headers=headers,
        json={
            "title": "Contract Renewal",
            "raw_content": "Service contract expires on 2026-08-31.",
            "source_type": "manual",
            "item_type": "contract",
            "priority": "high",
            "due_at": "2026-08-31T00:00:00",
        },
    ).json()["data"]["id"]

    update_response = client.put(
        f"/api/v1/inbox/items/{item_id}",
        headers=headers,
        json={"summary": "服务合同将于 2026-08-31 到期", "status": "completed"},
    )
    assert update_response.status_code == status.HTTP_200_OK

    rebuild_response = client.post("/api/v1/search/rebuild-index", headers=headers)
    assert rebuild_response.status_code == status.HTTP_200_OK
    assert rebuild_response.json()["data"]["indexed_count"] >= 1

    search_response = client.post(
        "/api/v1/search/semantic",
        headers=headers,
        json={"query": "有哪些合同快到期？", "top_k": 5},
    )
    assert search_response.status_code == status.HTTP_200_OK
    assert any(source["item_id"] == item_id for source in search_response.json()["data"])
