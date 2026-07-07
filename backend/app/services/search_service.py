from __future__ import annotations

import json
from datetime import datetime
from typing import Any

from fastapi import status
from sqlalchemy.orm import Session

from app.ai.embeddings import BaseEmbeddingProvider, build_embedding_provider
from app.ai.prompts.search_prompts import rag_answer_prompt
from app.ai.providers import build_provider
from app.ai.vectorstores.vector_store import VectorStore
from app.core.exceptions import BusinessException
from app.models.inbox_item import InboxItem
from app.models.user import User
from app.models.vector_document import VectorDocument
from app.repositories.inbox_ai_result_repository import InboxAIResultRepository
from app.repositories.inbox_item_repository import InboxItemRepository
from app.repositories.vector_document_repository import VectorDocumentRepository
from app.schemas.search import RagAnswerResponse, RebuildIndexResponse, SearchSource
from app.services.tag_service import TagService


class SearchService:
    def __init__(self, db: Session, embedding_provider: BaseEmbeddingProvider | None = None):
        self.db = db
        self.item_repository = InboxItemRepository(db)
        self.ai_result_repository = InboxAIResultRepository(db)
        self.vector_repository = VectorDocumentRepository(db)
        self.embedding_provider = embedding_provider or build_embedding_provider()
        self.vector_store = VectorStore()

    def index_inbox_item(self, item_id: int) -> VectorDocument:
        item = self.get_item_or_raise(item_id)
        parsed_result = self._get_item_parsed_result(item.id)
        tags = [tag.name for tag in TagService(self.db).get_item_tags(item.id)]
        content = self._build_index_content(item, parsed_result, tags)
        metadata = {
            "user_id": item.user_id,
            "item_id": item.id,
            "title": item.title,
            "summary": item.summary,
            "item_type": item.item_type,
            "tags": tags,
            "due_at": item.due_at.isoformat() if item.due_at else None,
        }
        vector_id = f"user:{item.user_id}:item:{item.id}"
        embedding = self.embedding_provider.embed_query(content)

        self.vector_store.delete_by_item_id(user_id=item.user_id, item_id=item.id)
        self.vector_repository.delete_by_item_id(item.id)

        self.vector_store.add_document(
            user_id=item.user_id,
            vector_id=vector_id,
            content=content,
            metadata=metadata,
            embedding=embedding,
        )
        return self.vector_repository.create(
            VectorDocument(
                user_id=item.user_id,
                item_id=item.id,
                content=content,
                metadata_json=metadata,
                vector_id=vector_id,
                embedding_provider=self.embedding_provider.provider_name,
            )
        )

    def semantic_search(self, current_user: User, query: str, top_k: int = 5) -> list[SearchSource]:
        query_embedding = self.embedding_provider.embed_query(query)
        hits = self.vector_store.search(user_id=current_user.id, query_embedding=query_embedding, top_k=top_k)
        results: list[SearchSource] = []
        for hit in hits:
            item_id = int(hit.metadata.get("item_id"))
            item = self.item_repository.get_by_id(item_id)
            if item is None:
                continue
            try:
                self.check_user_permission(current_user, item)
            except BusinessException:
                continue
            results.append(
                SearchSource(
                    item_id=item.id,
                    title=item.title,
                    summary=item.summary,
                    score=round(float(hit.score), 4),
                    item_type=item.item_type,
                    due_at=item.due_at,
                    metadata=hit.metadata,
                )
            )
        return results

    def rag_answer(self, current_user: User, question: str, top_k: int = 5) -> RagAnswerResponse:
        sources = self.semantic_search(current_user, question, top_k=top_k)
        if not sources or all(source.score < 0.15 for source in sources):
            return RagAnswerResponse(answer="未在你的生活事务记录中找到相关信息", sources=[])

        context = self.build_context(sources)
        llm_response = self._try_generate_answer_with_llm(question, context)
        if llm_response is not None:
            return llm_response

        answer_lines = []
        for index, source in enumerate(sources[:3], start=1):
            due_text = source.due_at.strftime("%Y-%m-%d %H:%M:%S") if source.due_at else "未记录截止时间"
            summary = source.summary or "无摘要"
            answer_lines.append(f"{index}. {source.title}：{summary}，截止/相关时间：{due_text}")
        return RagAnswerResponse(answer="\n".join(answer_lines), sources=sources[:3])

    def build_context(self, sources: list[SearchSource]) -> str:
        lines = []
        for source in sources:
            due_text = source.due_at.strftime("%Y-%m-%d %H:%M:%S") if source.due_at else "null"
            lines.append(
                json.dumps(
                    {
                        "item_id": source.item_id,
                        "title": source.title,
                        "summary": source.summary,
                        "item_type": source.item_type,
                        "due_at": due_text,
                        "score": source.score,
                    },
                    ensure_ascii=False,
                )
            )
        return "\n".join(lines)

    def rebuild_user_index(self, current_user: User) -> RebuildIndexResponse:
        items, _ = self.item_repository.list_by_user(current_user.id, self._all_items_query())
        documents: list[dict[str, Any]] = []
        self.vector_repository.delete_by_user_id(current_user.id)
        for item in items:
            parsed_result = self._get_item_parsed_result(item.id)
            tags = [tag.name for tag in TagService(self.db).get_item_tags(item.id)]
            content = self._build_index_content(item, parsed_result, tags)
            metadata = {
                "user_id": item.user_id,
                "item_id": item.id,
                "title": item.title,
                "summary": item.summary,
                "item_type": item.item_type,
                "tags": tags,
                "due_at": item.due_at.isoformat() if item.due_at else None,
            }
            vector_id = f"user:{item.user_id}:item:{item.id}"
            embedding = self.embedding_provider.embed_query(content)
            documents.append(
                {
                    "vector_id": vector_id,
                    "content": content,
                    "metadata": metadata,
                    "embedding": embedding,
                }
            )
            self.vector_repository.create(
                VectorDocument(
                    user_id=item.user_id,
                    item_id=item.id,
                    content=content,
                    metadata_json=metadata,
                    vector_id=vector_id,
                    embedding_provider=self.embedding_provider.provider_name,
                )
            )
        self.vector_store.rebuild_user_index(user_id=current_user.id, documents=documents)
        return RebuildIndexResponse(indexed_count=len(documents))

    def check_user_permission(self, current_user: User, item: InboxItem) -> None:
        if item.user_id != current_user.id and current_user.role != "admin":
            raise BusinessException("Inbox item not found.", status_code=status.HTTP_404_NOT_FOUND)

    def get_item_or_raise(self, item_id: int) -> InboxItem:
        item = self.item_repository.get_by_id(item_id)
        if item is None:
            raise BusinessException("Inbox item not found.", status_code=status.HTTP_404_NOT_FOUND)
        return item

    def _build_index_content(self, item: InboxItem, parsed_result: dict[str, Any], tags: list[str]) -> str:
        content_parts = [
            f"title: {item.title}",
            f"raw_content: {item.raw_content}",
            f"summary: {item.summary or ''}",
            f"item_type: {item.item_type or ''}",
            f"entities: {json.dumps(parsed_result.get('entities', {}), ensure_ascii=False)}",
            f"tags: {', '.join(tags)}",
            f"due_at: {item.due_at.isoformat() if item.due_at else ''}",
        ]
        return "\n".join(content_parts)

    def _get_item_parsed_result(self, item_id: int) -> dict[str, Any]:
        ai_result = self.ai_result_repository.get_latest_by_item_id(item_id)
        if ai_result is None:
            return {"entities": {}}
        return ai_result.parsed_result or {"entities": {}}

    def _try_generate_answer_with_llm(self, question: str, context: str) -> RagAnswerResponse | None:
        try:
            provider = build_provider()
        except BusinessException:
            return None
        completion = provider.chat_json(rag_answer_prompt(question, context))
        try:
            parsed = json.loads(completion.content)
        except json.JSONDecodeError:
            return None
        answer = parsed.get("answer") or "未在你的生活事务记录中找到相关信息"
        sources_payload = parsed.get("sources") or []
        sources = [SearchSource(**source) for source in sources_payload]
        return RagAnswerResponse(answer=answer, sources=sources)

    def _all_items_query(self):
        from app.schemas.inbox_item import InboxItemListQuery

        return InboxItemListQuery(page=1, page_size=100)
