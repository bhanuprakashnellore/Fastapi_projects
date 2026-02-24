# routes/aggregate.py
import asyncio
import time
from fastapi import APIRouter

router = APIRouter(prefix="/aggregate", tags=["aggregation"])

async def fetch_weather(city: str) -> dict:
    data = await weather_client.get("/weather", {"q": city, "appid": "KEY"})
    if "error" in data:
        return {"source": "weather", "status": "error", "data": data}
    return {
        "source": "weather",
        "status": "ok",
        "data": {
            "temp": data["main"]["temp"],
            "description": data["weather"][0]["description"],
            "city": city
        }
    }

@router.get("/{city}")
async def aggregate(city: str):
    start = time.perf_counter()
    
    results = await asyncio.gather(
        fetch_weather(city),
        fetch_news(city),
        return_exceptions=True
    )
    
    elapsed = time.perf_counter() - start
    
    return {
        "city": city,
        "results": results,
        "timing_ms": round(elapsed * 1000, 2),
        "sources_ok": sum(1 for r in results if isinstance(r, dict) and r.get("status") == "ok")
    }