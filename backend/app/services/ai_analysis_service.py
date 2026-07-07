from __future__ import annotations

import ast
import json
import re
from datetime import datetime
from typing import Any

from fastapi import status
from sqlalchemy.orm import Session

from app.ai.prompts.lifeinbox_prompts import classify_prompt, extract_prompt
from app.ai.providers import BaseLLMProvider, LLMChatJSONResult, build_provider
from app.core.exceptions import BusinessException
from app.core.logging import get_logger
from app.models.inbox_ai_result import InboxAIResult
from app.models.inbox_item import InboxItem
from app.models.user import User
from app.repositories.inbox_ai_result_repository import InboxAIResultRepository
from app.repositories.inbox_item_repository import InboxItemRepository
from app.schemas.ai_analysis import AIAnalysisResponse, AIParsedResult
from app.schemas.inbox_item import InboxItemUpdate
from app.services.reminder_service import ReminderService
from app.services.search_service import SearchService
from app.services.tag_service import TagService

DEFAULT_PARSED_RESULT: dict[str, Any] = {
    "item_type": "other",
    "summary": "",
    "priority": "medium",
    "entities": {
        "amount": None,
        "currency": None,
        "merchant": None,
        "order_no": None,
        "tracking_no": None,
        "document_name": None,
        "person_name": None,
        "phone": None,
        "address": None,
        "occurred_at": None,
        "due_at": None,
    },
    "reminder": {
        "should_remind": False,
        "remind_at": None,
        "reason": "",
    },
    "tags": [],
    "risk_level": "none",
    "risk_reason": "",
}

logger = get_logger(__name__)


class AIAnalysisService:
    def __init__(self, db: Session, provider: BaseLLMProvider | None = None):
        self.db = db
        self.item_repository = InboxItemRepository(db)
        self.result_repository = InboxAIResultRepository(db)
        self.provider = provider

    def analyze_inbox_item(self, current_user: User, item_id: int) -> AIAnalysisResponse:
        item = self.item_repository.get_by_id(item_id)
        item = self._ensure_item_access(current_user, item)
        return self._analyze_item(item)

    def analyze_item_by_system(self, item_id: int) -> AIAnalysisResponse:
        item = self.get_item_or_raise(item_id)
        return self._analyze_item(item)

    def get_latest_result(self, current_user: User, item_id: int) -> AIAnalysisResponse:
        item = self.item_repository.get_by_id(item_id)
        item = self._ensure_item_access(current_user, item)
        result = self.result_repository.get_latest_by_item_id(item.id)
        if result is None:
            raise BusinessException("AI analysis result not found.", status_code=status.HTTP_404_NOT_FOUND)
        return AIAnalysisResponse.model_validate(result)

    def get_item_or_raise(self, item_id: int) -> InboxItem:
        item = self.item_repository.get_by_id(item_id)
        if item is None:
            raise BusinessException("Inbox item not found.", status_code=status.HTTP_404_NOT_FOUND)
        return item

    def classify_content(self, provider: BaseLLMProvider, item: InboxItem, content: str) -> dict[str, Any]:
        completion = provider.chat_json(classify_prompt(item.title, content))
        parsed = self.parse_ai_json(completion.content)
        parsed["_completion"] = completion
        return parsed

    def extract_entities(
        self,
        provider: BaseLLMProvider,
        item: InboxItem,
        content: str,
        classified_type: str | None,
    ) -> tuple[dict[str, Any], LLMChatJSONResult]:
        completion = provider.chat_json(extract_prompt(item.title, content, classified_type))
        parsed = self.parse_ai_json(completion.content)
        if classified_type and parsed["item_type"] == "other":
            parsed["item_type"] = classified_type
        return parsed, completion

    def parse_ai_json(self, raw_content: str) -> dict[str, Any]:
        content = self._strip_markdown_code_fences(raw_content)
        json_text = self._extract_json_payload(content)
        parsed = self._loads_lenient_json(json_text)
        merged = self._merge_with_defaults(parsed)
        normalized = AIParsedResult.model_validate(merged).model_dump()
        normalized["summary"] = normalized["summary"][:100]
        normalized["entities"]["occurred_at"] = self._normalize_datetime_string(normalized["entities"]["occurred_at"])
        normalized["entities"]["due_at"] = self._normalize_datetime_string(normalized["entities"]["due_at"])
        normalized["reminder"]["remind_at"] = self._normalize_datetime_string(normalized["reminder"]["remind_at"])
        normalized["tags"] = [str(tag).strip() for tag in normalized["tags"] if str(tag).strip()]
        return normalized

    def save_ai_result(
        self,
        *,
        item: InboxItem,
        provider: BaseLLMProvider,
        parsed_result: dict[str, Any],
        responses: list[LLMChatJSONResult],
    ) -> InboxAIResult:
        raw_response = {
            "classify": responses[0].raw_response or responses[0].content,
            "extract": responses[-1].raw_response or responses[-1].content,
        }
        result = InboxAIResult(
            item_id=item.id,
            user_id=item.user_id,
            provider=provider.provider_name,
            model_name=provider.model_name,
            prompt_version="v1",
            input_tokens=sum(response.input_tokens for response in responses),
            output_tokens=sum(response.output_tokens for response in responses),
            raw_response=json.dumps(raw_response, ensure_ascii=False),
            parsed_result=parsed_result,
            item_type=parsed_result["item_type"],
            summary=parsed_result["summary"],
            priority=parsed_result["priority"],
            entities_json=parsed_result["entities"],
            tags_json=parsed_result["tags"],
            risk_level=parsed_result["risk_level"],
            risk_reason=parsed_result["risk_reason"],
        )
        return self.result_repository.create(result)

    def update_inbox_item_from_ai_result(self, item: InboxItem, parsed_result: dict[str, Any]) -> InboxItem:
        due_at = self._parse_datetime(parsed_result["entities"].get("due_at"))
        occurred_at = self._parse_datetime(parsed_result["entities"].get("occurred_at"))
        return self.item_repository.update(
            item,
            InboxItemUpdate(
                item_type=parsed_result["item_type"],
                summary=parsed_result["summary"],
                priority=parsed_result["priority"],
                occurred_at=occurred_at or item.occurred_at,
                due_at=due_at or item.due_at,
                status="completed",
            ),
        )

    def _build_provider(self) -> BaseLLMProvider:
        return build_provider()

    def _analyze_item(self, item: InboxItem) -> AIAnalysisResponse:
        try:
            provider = self.provider or self._build_provider()
            content = self._get_analysis_content(item)
            logger.info(
                "Analyzing inbox item %s for user %s with content preview: %s",
                item.id,
                item.user_id,
                content[:200].replace("\n", " "),
            )
            classified = self.classify_content(provider, item, content)
            extracted, extract_completion = self.extract_entities(provider, item, content, classified["item_type"])
            saved = self.save_ai_result(
                item=item,
                provider=provider,
                parsed_result=extracted,
                responses=[classified["_completion"], extract_completion],
            )
            self.update_inbox_item_from_ai_result(item, extracted)
            ReminderService(self.db).create_from_ai_result(item, extracted)
            TagService(self.db).sync_ai_tags(item, extracted.get("tags", []))
            SearchService(self.db).index_inbox_item(item.id)
            return AIAnalysisResponse.model_validate(saved)
        except BusinessException:
            self._mark_item_failed(item)
            raise
        except Exception as exc:
            self._mark_item_failed(item)
            raise BusinessException(f"AI analysis failed: {exc}", status_code=status.HTTP_502_BAD_GATEWAY) from exc

    def _ensure_item_access(self, current_user: User, item: InboxItem | None) -> InboxItem:
        if item is None:
            raise BusinessException("Inbox item not found.", status_code=status.HTTP_404_NOT_FOUND)
        if current_user.role != "admin" and item.user_id != current_user.id:
            raise BusinessException("Inbox item not found.", status_code=status.HTTP_404_NOT_FOUND)
        return item

    def _mark_item_failed(self, item: InboxItem) -> None:
        if item is None:
            return
        self.item_repository.update(item, InboxItemUpdate(status="failed"))

    def _strip_markdown_code_fences(self, raw_content: str) -> str:
        return re.sub(r"^```(?:json)?\s*|\s*```$", "", raw_content.strip(), flags=re.IGNORECASE | re.DOTALL)

    def _extract_json_payload(self, raw_content: str) -> str:
        start = raw_content.find("{")
        end = raw_content.rfind("}")
        if start == -1 or end == -1 or end < start:
            raise BusinessException("AI response did not contain a valid JSON object.", status_code=status.HTTP_502_BAD_GATEWAY)
        return raw_content[start : end + 1]

    def _loads_lenient_json(self, json_text: str) -> dict[str, Any]:
        try:
            return json.loads(json_text)
        except json.JSONDecodeError:
            cleaned = re.sub(r",(\s*[}\]])", r"\1", json_text)
            cleaned = cleaned.replace("\u201c", '"').replace("\u201d", '"').replace("\u2019", "'")
            try:
                return json.loads(cleaned)
            except json.JSONDecodeError:
                python_like = re.sub(r"\btrue\b", "True", cleaned, flags=re.IGNORECASE)
                python_like = re.sub(r"\bfalse\b", "False", python_like, flags=re.IGNORECASE)
                python_like = re.sub(r"\bnull\b", "None", python_like, flags=re.IGNORECASE)
                parsed = ast.literal_eval(python_like)
                if not isinstance(parsed, dict):
                    raise BusinessException("AI response JSON must be an object.", status_code=status.HTTP_502_BAD_GATEWAY)
                return parsed

    def _merge_with_defaults(self, parsed: dict[str, Any]) -> dict[str, Any]:
        merged = json.loads(json.dumps(DEFAULT_PARSED_RESULT))
        for key, value in parsed.items():
            if key in {"entities", "reminder"} and isinstance(value, dict):
                merged[key].update(value)
            else:
                merged[key] = value
        return merged

    def _normalize_datetime_string(self, value: str | None) -> str | None:
        parsed = self._parse_datetime(value)
        if parsed is None:
            return None
        return parsed.strftime("%Y-%m-%d %H:%M:%S")

    def _parse_datetime(self, value: Any) -> datetime | None:
        if value in (None, ""):
            return None
        if isinstance(value, datetime):
            return value

        text = str(value).strip().replace("T", " ")
        candidates = [
            "%Y-%m-%d %H:%M:%S",
            "%Y-%m-%d %H:%M",
            "%Y/%m/%d %H:%M:%S",
            "%Y/%m/%d %H:%M",
            "%Y-%m-%d",
            "%Y/%m/%d",
        ]
        for fmt in candidates:
            try:
                parsed = datetime.strptime(text, fmt)
                if fmt in {"%Y-%m-%d", "%Y/%m/%d"}:
                    return parsed.replace(hour=0, minute=0, second=0, microsecond=0)
                return parsed
            except ValueError:
                continue

        try:
            return datetime.fromisoformat(text)
        except ValueError:
            return None

    def _get_analysis_content(self, item: InboxItem) -> str:
        content = (item.raw_content or "").strip()
        if content:
            return content
        fallback_title = (item.title or "").strip()
        if fallback_title:
            return fallback_title
        raise BusinessException("Inbox item content is empty, cannot run AI analysis.", status_code=status.HTTP_400_BAD_REQUEST)
