# cache.py
from cachetools import TTLCache
from fastapi import Response

# Cache with 100 entries, 5-minute TTL
cache = TTLCache(maxsize=100, ttl=300)

@router.get("/{city}")
async def aggregate(city: str, response: Response, no_cache: bool = False):
    cache_key = f"aggregate:{city.lower()}"
    
    if not no_cache and cache_key in cache:
        response.headers["X-Cache"] = "HIT"
        return cache[cache_key]
    
    response.headers["X-Cache"] = "MISS"
    
    start = time.perf_counter()
    results = await asyncio.gather(
        fetch_weather(city),
        fetch_news(city),
        return_exceptions=True
    )
    elapsed = time.perf_counter() - start
    
    data = {
        "city": city,
        "results": results,
        "timing_ms": round(elapsed * 1000, 2)
    }
    
    cache[cache_key] = data
    return data

@router.delete("/cache")
async def clear_cache():
    cache.clear()
    return {"message": "Cache cleared"}