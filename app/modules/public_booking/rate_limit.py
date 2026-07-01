from fastapi import HTTPException, Request, status

from app.core.redis import get_redis

_WINDOW_SECONDS = 60
_MAX_REQUESTS = 10


async def rate_limit(request: Request) -> None:
    """Fixed-window limiter keyed by client IP — the public booking API has no auth, so
    this is the only thing standing between it and abuse."""
    client_ip = request.client.host if request.client else "unknown"
    key = f"public-booking-rate:{client_ip}"
    redis_client = get_redis()
    count = await redis_client.incr(key)
    if count == 1:
        await redis_client.expire(key, _WINDOW_SECONDS)
    if count > _MAX_REQUESTS:
        raise HTTPException(status_code=status.HTTP_429_TOO_MANY_REQUESTS, detail="Too many requests")
