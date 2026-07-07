import json
import logging

from redis import Redis
from redis.exceptions import RedisError

from app.core.settings import get_settings

logger = logging.getLogger(__name__)


class CacheService:
    def __init__(self):
        settings = get_settings()
        self.ttl = settings.cache_ttl_seconds
        self.client = Redis.from_url(settings.redis_url, decode_responses=True)

    def get_json(self, key: str):
        try:
            raw = self.client.get(key)
            return json.loads(raw) if raw else None
        except (RedisError, json.JSONDecodeError):
            logger.warning("Cache read failed for key %s", key)
            return None

    def set_json(self, key: str, value: dict) -> None:
        try:
            self.client.setex(key, self.ttl, json.dumps(value, default=str))
        except RedisError:
            logger.warning("Cache write failed for key %s", key)

    def delete(self, key: str) -> None:
        try:
            self.client.delete(key)
        except RedisError:
            logger.warning("Cache delete failed for key %s", key)
