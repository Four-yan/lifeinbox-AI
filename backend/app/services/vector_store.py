import logging
from pathlib import Path

from app.core.settings import get_settings

logger = logging.getLogger(__name__)


class VectorStoreService:
    def __init__(self):
        self.settings = get_settings()
        self.collection = None
        if self.settings.vector_store_provider != "chroma":
            return

        try:
            import chromadb

            client = chromadb.PersistentClient(path=str(Path(self.settings.vector_store_path)))
            self.collection = client.get_or_create_collection("lifeinbox-items")
        except Exception as exc:  # pragma: no cover
            logger.warning("Vector store unavailable: %s", exc)

    def index_inbox_item(self, item_id: int, title: str, content: str, metadata: dict) -> None:
        if self.collection is None:
            return
        self.collection.upsert(
            ids=[str(item_id)],
            documents=[f"{title}\n{content}"],
            metadatas=[metadata],
        )
