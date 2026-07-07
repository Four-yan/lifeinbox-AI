import json
from functools import lru_cache

from redis import Redis
from redis.exceptions import RedisError

from app.core.config import get_settings


@lru_cache
def get_redis_client() -> Redis:
    settings = get_settings()
    return Redis.from_url(settings.redis_url, decode_responses=True)


def get_cache_json(key: str) -> dict | list | None:
    try:
        payload = get_redis_client().get(key)
    except (RedisError, OSError):
        return None
    if not payload:
        return None
    try:
        return json.loads(payload)
    except json.JSONDecodeError:
        return None


def set_cache_json(key: str, value: dict | list, ttl_seconds: int) -> bool:
    try:
        return bool(get_redis_client().setex(key, ttl_seconds, json.dumps(value, default=str)))
    except (RedisError, OSError, TypeError, ValueError):
        return False


def delete_cache(key: str) -> int:
    try:
        return int(get_redis_client().delete(key))
    except (RedisError, OSError):
        return 0


def get_dashboard_cache_key(user_id: int) -> str:
    return f"dashboard:{user_id}"


def invalidate_dashboard_cache(user_id: int) -> int:
    return delete_cache(get_dashboard_cache_key(user_id))
