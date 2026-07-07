from __future__ import annotations

import logging
import math
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from app.core.config import get_settings

logger = logging.getLogger(__name__)


@dataclass
class VectorSearchHit:
    vector_id: str
    score: float
    document: str
    metadata: dict[str, Any]


class _InMemoryVectorBackend:
    _collections: dict[str, dict[str, dict[str, Any]]] = {}

    def upsert(
        self,
        collection_name: str,
        *,
        vector_id: str,
        document: str,
        metadata: dict[str, Any],
        embedding: list[float],
    ) -> None:
        collection = self._collections.setdefault(collection_name, {})
        collection[vector_id] = {
            "document": document,
            "metadata": metadata,
            "embedding": embedding,
        }

    def search(self, collection_name: str, query_embedding: list[float], top_k: int) -> list[VectorSearchHit]:
        collection = self._collections.get(collection_name, {})
        hits: list[VectorSearchHit] = []
        for vector_id, payload in collection.items():
            score = _cosine_similarity(query_embedding, payload["embedding"])
            hits.append(
                VectorSearchHit(
                    vector_id=vector_id,
                    score=score,
                    document=payload["document"],
                    metadata=payload["metadata"],
                )
            )
        return sorted(hits, key=lambda hit: hit.score, reverse=True)[:top_k]

    def delete_by_prefix(self, collection_name: str, prefix: str) -> None:
        collection = self._collections.get(collection_name, {})
        for vector_id in [vector_id for vector_id in collection if vector_id.startswith(prefix)]:
            collection.pop(vector_id, None)

    def reset_collection(self, collection_name: str) -> None:
        self._collections[collection_name] = {}


class VectorStore:
    def __init__(self):
        self.settings = get_settings()
        self._memory_backend = _InMemoryVectorBackend()
        self._chroma_client = None
        if self.settings.vector_store_provider == "chroma":
            try:
                import chromadb

                self._chroma_client = chromadb.PersistentClient(path=str(Path(self.settings.vector_store_path)))
            except Exception as exc:  # pragma: no cover
                logger.warning("Chroma unavailable, falling back to in-memory vector store: %s", exc)

    def add_document(
        self,
        *,
        user_id: int,
        vector_id: str,
        content: str,
        metadata: dict[str, Any],
        embedding: list[float],
    ) -> None:
        collection_name = self._collection_name(user_id)
        if self._chroma_client is not None:
            collection = self._chroma_client.get_or_create_collection(collection_name)
            collection.upsert(
                ids=[vector_id],
                documents=[content],
                metadatas=[metadata],
                embeddings=[embedding],
            )
            return
        self._memory_backend.upsert(
            collection_name,
            vector_id=vector_id,
            document=content,
            metadata=metadata,
            embedding=embedding,
        )

    def search(self, *, user_id: int, query_embedding: list[float], top_k: int) -> list[VectorSearchHit]:
        collection_name = self._collection_name(user_id)
        if self._chroma_client is not None:
            collection = self._chroma_client.get_or_create_collection(collection_name)
            result = collection.query(query_embeddings=[query_embedding], n_results=top_k)
            ids = result.get("ids", [[]])[0]
            documents = result.get("documents", [[]])[0]
            metadatas = result.get("metadatas", [[]])[0]
            distances = result.get("distances", [[]])[0]
            hits: list[VectorSearchHit] = []
            for vector_id, document, metadata, distance in zip(ids, documents, metadatas, distances):
                score = 1.0 / (1.0 + float(distance))
                hits.append(VectorSearchHit(vector_id=vector_id, score=score, document=document, metadata=metadata or {}))
            return hits
        return self._memory_backend.search(collection_name, query_embedding, top_k)

    def delete_by_item_id(self, *, user_id: int, item_id: int) -> None:
        collection_name = self._collection_name(user_id)
        prefix = self._vector_id_prefix(user_id, item_id)
        if self._chroma_client is not None:
            collection = self._chroma_client.get_or_create_collection(collection_name)
            try:
                collection.delete(where={"item_id": item_id})
            except Exception:
                collection.delete(ids=[prefix])
            return
        self._memory_backend.delete_by_prefix(collection_name, prefix)

    def rebuild_user_index(self, *, user_id: int, documents: list[dict[str, Any]]) -> None:
        collection_name = self._collection_name(user_id)
        if self._chroma_client is not None:
            try:
                self._chroma_client.delete_collection(collection_name)
            except Exception:
                pass
            collection = self._chroma_client.get_or_create_collection(collection_name)
            if documents:
                collection.upsert(
                    ids=[doc["vector_id"] for doc in documents],
                    documents=[doc["content"] for doc in documents],
                    metadatas=[doc["metadata"] for doc in documents],
                    embeddings=[doc["embedding"] for doc in documents],
                )
            return
        self._memory_backend.reset_collection(collection_name)
        for doc in documents:
            self._memory_backend.upsert(
                collection_name,
                vector_id=doc["vector_id"],
                document=doc["content"],
                metadata=doc["metadata"],
                embedding=doc["embedding"],
            )

    def _collection_name(self, user_id: int) -> str:
        return f"lifeinbox-user-{user_id}"

    def _vector_id_prefix(self, user_id: int, item_id: int) -> str:
        return f"user:{user_id}:item:{item_id}"


def _cosine_similarity(left: list[float], right: list[float]) -> float:
    if not left or not right:
        return 0.0
    dot = sum(a * b for a, b in zip(left, right))
    left_norm = math.sqrt(sum(a * a for a in left))
    right_norm = math.sqrt(sum(b * b for b in right))
    if left_norm == 0 or right_norm == 0:
        return 0.0
    return dot / (left_norm * right_norm)
