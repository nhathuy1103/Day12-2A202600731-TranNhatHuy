"""Per-user sliding-window rate limiting backed by Redis."""
import time
import uuid

from fastapi import HTTPException

from app.config import settings
from app.storage import _redis, redis_available


_memory_windows: dict[str, list[float]] = {}


def check_rate_limit(user_id: str) -> None:
    now = time.time()
    key = f"rate:{user_id}"

    if redis_available():
        pipeline = _redis.pipeline()
        pipeline.zremrangebyscore(key, 0, now - 60)
        pipeline.zcard(key)
        _, count = pipeline.execute()
        if count >= settings.rate_limit_per_minute:
            raise HTTPException(status_code=429, detail="Rate limit exceeded")
        _redis.zadd(key, {f"{now}:{uuid.uuid4().hex}": now})
        _redis.expire(key, 60)
        return

    window = [stamp for stamp in _memory_windows.get(key, []) if stamp >= now - 60]
    if len(window) >= settings.rate_limit_per_minute:
        raise HTTPException(status_code=429, detail="Rate limit exceeded")
    window.append(now)
    _memory_windows[key] = window
