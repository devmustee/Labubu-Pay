"""Optional Redis client: used for OTP and rate limiting when available."""

from __future__ import annotations

from typing import Any

from app.config import settings

_redis: Any | None = None
_redis_failed: bool = False


def get_redis():
    """Return a Redis client or None if Redis is unreachable or disabled."""
    global _redis, _redis_failed

    if not settings.redis_url or not str(settings.redis_url).strip():
        return None
    if _redis_failed:
        return None
    if _redis is not None:
        return _redis

    try:
        import redis  # noqa: PLC0415 — optional at import time for tests without redis

        client = redis.from_url(settings.redis_url, decode_responses=True)
        client.ping()
        _redis = client
        return _redis
    except Exception:  # noqa: BLE001 — degrade gracefully
        _redis_failed = True
        return None


def reset_redis_state_for_tests() -> None:
    """Reset module state (tests only)."""
    global _redis, _redis_failed
    _redis = None
    _redis_failed = False
