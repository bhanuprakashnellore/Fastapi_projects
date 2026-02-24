# cache.py
import json
import redis.asyncio as aioredis
from functools import wraps

redis_client = aioredis.from_url("redis://localhost:6379", decode_responses=True)

def cache_response(ttl: int = 300, prefix: str = "cache"):
    """Decorator that caches endpoint responses in Redis."""
    def decorator(func):
        @wraps(func)
        async def wrapper(*args, **kwargs):
            key = f"{prefix}:{func.__name__}:{hash(str(args) + str(kwargs))}"
            
            cached = await redis_client.get(key)
            if cached:
                return json.loads(cached)
            
            result = await func(*args, **kwargs)
            await redis_client.setex(key, ttl, json.dumps(result, default=str))
            return result
        return wrapper
    return decorator

# Usage:
@router.get("/expensive-query")
@cache_response(ttl=600)
async def expensive_query(db=Depends(get_db)):
    result = await db.execute(select(func.count()).select_from(Order))
    return {"total_orders": result.scalar()}