import json

from fastapi import status

from app.ai.providers.base import LLMChatJSONResult
from app.ai.prompts.lifeinbox_prompts import classify_prompt, extract_prompt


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
                "usage": {"input_tokens": 11, "output_tokens": 7},
            },
            {
                "content": """```json
                {
                  "item_type": "bill",
                  "summary": "招商银行信用卡账单，本期应还 888.50 元，截止到 2026-07-20。",
                  "priority": "high",
                  "entities": {
                    "amount": "888.50",
                    "currency": "CNY",
                    "merchant": "招商银行",
                    "order_no": null,
                    "tracking_no": null,
                    "document_name": null,
                    "person_name": null,
                    "phone": null,
                    "address": null,
                    "occurred_at": "2026/07/01",
                    "due_at": "2026-07-20 23:59"
                  },
                  "reminder": {
                    "should_remind": true,
                    "remind_at": "2026-07-18 09:00",
                    "reason": "账单即将到期"
                  },
                  "tags": ["信用卡", "账单"],
                  "risk_level": "medium",
                  "risk_reason": "存在逾期还款风险"
                }
                ```""",
                "usage": {"input_tokens": 33, "output_tokens": 55},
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


class _PromptInspectingProvider:
    provider_name = "inspect"
    model_name = "inspect-model"

    def __init__(self):
        self.prompts: list[str] = []
        self._responses = [
            json.dumps({"item_type": "bill"}),
            json.dumps(
                {
                    "item_type": "bill",
                    "summary": "招商银行信用卡账单，本期应还 2680.50 元，还款日为 2026-07-20。",
                    "priority": "high",
                    "entities": {
                        "amount": "2680.50",
                        "currency": "CNY",
                        "merchant": "招商银行",
                        "due_at": "2026-07-20",
                    },
                    "reminder": {
                        "should_remind": True,
                        "remind_at": "2026-07-18 09:00:00",
                        "reason": "信用卡账单即将到期",
                    },
                    "tags": ["账单", "信用卡"],
                    "risk_level": "medium",
                    "risk_reason": "存在逾期还款风险",
                },
                ensure_ascii=False,
            ),
        ]

    def chat_json(self, prompt: str) -> LLMChatJSONResult:
        self.prompts.append(prompt)
        return LLMChatJSONResult(content=self._responses.pop(0))


def test_prompts_include_real_raw_content_and_are_not_garbled():
    title = "招商银行信用卡账单"
    raw_content = "我收到招商银行信用卡账单，本期应还金额 2680.50 元，还款日为 2026-07-20，请按时还款。"

    classify_text = classify_prompt(title, raw_content)
    extract_text = extract_prompt(title, raw_content, "bill")

    assert raw_content in classify_text
    assert raw_content in extract_text
    assert "{{content}}" not in classify_text
    assert "{{content}}" not in extract_text
    assert "你是 LifeInbox AI 的生活事务分类器" in classify_text
    assert "你是 LifeInbox AI 的生活事务信息提取助手" in extract_text


def test_analyze_endpoint_reads_raw_content_from_db_and_passes_it_to_provider(client, monkeypatch):
    from app.services.ai_analysis_service import AIAnalysisService

    headers = _register_and_login(client, email="ai-prompt@example.com", username="ai_prompt")
    raw_content = "我收到招商银行信用卡账单，本期应还金额 2680.50 元，还款日为 2026-07-20，请按时还款。"

    create_response = client.post(
        "/api/v1/inbox/items",
        headers=headers,
        json={
            "title": "招商银行信用卡账单",
            "raw_content": raw_content,
            "source_type": "manual",
        },
    )
    assert create_response.status_code == status.HTTP_201_CREATED
    item_id = create_response.json()["data"]["id"]
    assert create_response.json()["data"]["raw_content"] == raw_content

    provider = _PromptInspectingProvider()
    monkeypatch.setattr(AIAnalysisService, "_build_provider", lambda self: provider)

    analyze_response = client.post(f"/api/v1/ai/items/{item_id}/analyze", headers=headers)

    assert analyze_response.status_code == status.HTTP_200_OK
    assert len(provider.prompts) == 2
    assert all(raw_content in prompt for prompt in provider.prompts)
    payload = analyze_response.json()["data"]
    assert payload["item_type"] == "bill"
    assert payload["summary"].startswith("招商银行信用卡账单")
    assert payload["entities_json"]["amount"] == "2680.50"
    assert payload["entities_json"]["currency"] == "CNY"
    assert payload["entities_json"]["merchant"] == "招商银行"
    assert payload["parsed_result"]["reminder"]["should_remind"] is True


def test_parse_ai_json_handles_markdown_nonstandard_json_and_missing_fields(client):
    from app.services.ai_analysis_service import AIAnalysisService

    db = client.app.state.testing_session_local()
    try:
        service = AIAnalysisService(db, provider=_FakeProvider())
        parsed = service.parse_ai_json(
            """```json
            {
              "item_type": "document",
              "summary": "身份证将在 2026/09/01 到期",
              "priority": "high",
              "entities": {
                "document_name": "居民身份证",
                "due_at": "2026/09/01"
              },
              "reminder": {
                "should_remind": true,
                "remind_at": "2026-08-25 08:00",
                "reason": "证件将到期"
              },
              "tags": ["证件到期",],
              "risk_level": "high",
              "risk_reason": "可能影响出行和办事"
            }
            ```"""
        )
    finally:
        db.close()

    assert parsed["item_type"] == "document"
    assert parsed["priority"] == "high"
    assert parsed["entities"]["document_name"] == "居民身份证"
    assert parsed["entities"]["due_at"] == "2026-09-01 00:00:00"
    assert parsed["entities"]["amount"] is None
    assert parsed["reminder"]["remind_at"] == "2026-08-25 08:00:00"
    assert parsed["tags"] == ["证件到期"]


def test_analyze_endpoint_saves_result_and_updates_inbox_item(client, monkeypatch):
    from app.services.ai_analysis_service import AIAnalysisService

    headers = _register_and_login(client, email="ai-owner@example.com", username="ai_owner")

    create_response = client.post(
        "/api/v1/inbox/items",
        headers=headers,
        json={
            "title": "招商银行信用卡账单",
            "raw_content": "本期应还人民币 888.50 元，请于 2026-07-20 前完成还款。",
            "source_type": "manual",
        },
    )
    assert create_response.status_code == status.HTTP_201_CREATED
    item_id = create_response.json()["data"]["id"]

    monkeypatch.setattr(AIAnalysisService, "_build_provider", lambda self: _FakeProvider())

    analyze_response = client.post(f"/api/v1/ai/items/{item_id}/analyze", headers=headers)

    assert analyze_response.status_code == status.HTTP_200_OK
    payload = analyze_response.json()["data"]
    assert payload["item_id"] == item_id
    assert payload["provider"] == "fake"
    assert payload["item_type"] == "bill"
    assert payload["priority"] == "high"
    assert payload["entities_json"]["amount"] == "888.50"
    assert payload["tags_json"] == ["信用卡", "账单"]
    assert payload["parsed_result"]["reminder"]["should_remind"] is True

    detail_response = client.get(f"/api/v1/inbox/items/{item_id}", headers=headers)
    assert detail_response.status_code == status.HTTP_200_OK
    item_payload = detail_response.json()["data"]
    assert item_payload["status"] == "completed"
    assert item_payload["item_type"] == "bill"
    assert item_payload["priority"] == "high"
    assert item_payload["due_at"].startswith("2026-07-20T23:59:00")

    result_response = client.get(f"/api/v1/ai/items/{item_id}/result", headers=headers)
    assert result_response.status_code == status.HTTP_200_OK
    assert result_response.json()["data"]["summary"] == payload["summary"]


def test_analyze_endpoint_marks_item_failed_when_provider_is_not_configured(client):
    headers = _register_and_login(client, email="ai-fail@example.com", username="ai_fail")

    create_response = client.post(
        "/api/v1/inbox/items",
        headers=headers,
        json={
            "title": "待分析通知",
            "raw_content": "请帮我识别这个生活通知。",
            "source_type": "manual",
        },
    )
    item_id = create_response.json()["data"]["id"]

    analyze_response = client.post(f"/api/v1/ai/items/{item_id}/analyze", headers=headers)

    assert analyze_response.status_code == status.HTTP_400_BAD_REQUEST
    assert "API key" in analyze_response.json()["detail"]

    detail_response = client.get(f"/api/v1/inbox/items/{item_id}", headers=headers)
    assert detail_response.status_code == status.HTTP_200_OK
    assert detail_response.json()["data"]["status"] == "failed"
