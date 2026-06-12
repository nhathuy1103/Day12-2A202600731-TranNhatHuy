"""Monthly per-user budget protection backed by Redis."""
from datetime import datetime, timezone

from fastapi import HTTPException

from app.config import settings
from app.storage import _redis, redis_available


_memory_costs: dict[str, float] = {}


def _key(user_id: str) -> str:
    month = datetime.now(timezone.utc).strftime("%Y-%m")
    return f"budget:{user_id}:{month}"


def current_spend(user_id: str) -> float:
    key = _key(user_id)
    if redis_available():
        return float(_redis.get(key) or 0)
    return _memory_costs.get(key, 0.0)


def check_budget(user_id: str, estimated_cost: float) -> None:
    if current_spend(user_id) + estimated_cost > settings.monthly_budget_usd:
        raise HTTPException(status_code=402, detail="Monthly budget exceeded")


def record_usage(user_id: str, cost: float) -> float:
    key = _key(user_id)
    if redis_available():
        value = float(_redis.incrbyfloat(key, cost))
        _redis.expire(key, 32 * 24 * 60 * 60)
        return value
    _memory_costs[key] = _memory_costs.get(key, 0.0) + cost
    return _memory_costs[key]
