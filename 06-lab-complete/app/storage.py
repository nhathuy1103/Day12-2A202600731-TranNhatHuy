"""Redis-backed state with a development-only memory fallback."""
import json
from datetime import datetime, timezone

import redis

from app.config import settings


_redis = redis.from_url(settings.redis_url, decode_responses=True)
_memory: dict[str, list[dict]] = {}


def redis_available() -> bool:
    try:
        return bool(_redis.ping())
    except redis.RedisError:
        return False


def storage_backend() -> str:
    return "redis" if redis_available() else "memory-fallback"


def get_history(user_id: str) -> list[dict]:
    key = f"history:{user_id}"
    if redis_available():
        return [json.loads(item) for item in _redis.lrange(key, 0, -1)]
    return list(_memory.get(key, []))


def append_history(user_id: str, role: str, content: str) -> list[dict]:
    key = f"history:{user_id}"
    message = {
        "role": role,
        "content": content,
        "timestamp": datetime.now(timezone.utc).isoformat(),
    }
    if redis_available():
        pipeline = _redis.pipeline()
        pipeline.rpush(key, json.dumps(message))
        pipeline.ltrim(key, -20, -1)
        pipeline.expire(key, settings.history_ttl_seconds)
        pipeline.execute()
        return get_history(user_id)

    history = _memory.setdefault(key, [])
    history.append(message)
    _memory[key] = history[-20:]
    return list(_memory[key])
