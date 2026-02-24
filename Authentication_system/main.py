from fastapi import FastAPI
from fastapi.responses import JSONResponse
import asyncio
import time
import httpx
from typing import Optional

# Initialize FastAPI app
app = FastAPI(
    title="API Aggregation System",
    description="Aggregates weather and news data for cities",
    version="1.0.0"
)

# ===== API Clients =====
class APIClient:
    """Reusable async HTTP client with timeout and error handling."""
    
    def __init__(self, base_url: str, timeout: float = 10.0):
        self.base_url = base_url
        self.timeout = timeout
    
    async def get(self, path: str, params: dict = None) -> Optional[dict]:
        try:
            async with httpx.AsyncClient(timeout=self.timeout) as client:
                response = await client.get(
                    f"{self.base_url}{path}",
                    params=params
                )
                response.raise_for_status()
                return response.json()
        except httpx.TimeoutException:
            return {"error": "Request timed out", "source": self.base_url}
        except httpx.HTTPStatusError as e:
            return {"error": f"HTTP {e.response.status_code}", "source": self.base_url}
        except Exception as e:
            return {"error": str(e), "source": self.base_url}

# Create specialized clients
weather_client = APIClient("https://api.openweathermap.org/data/2.5")
news_client = APIClient("https://newsapi.org/v2")

# ===== Routing =====
async def fetch_weather(city: str) -> dict:
    """Fetch weather data for a city."""
    data = await weather_client.get("/weather", {"q": city, "appid": "YOUR_OPENWEATHER_API_KEY"})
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

async def fetch_news(city: str) -> dict:
    """Fetch news data for a city."""
    data = await news_client.get("/everything", {"q": city, "sortBy": "publishedAt", "apiKey": "YOUR_NEWS_API_KEY"})
    if "error" in data:
        return {"source": "news", "status": "error", "data": data}
    articles = data.get("articles", [])[:3]  # Get top 3 articles
    return {
        "source": "news",
        "status": "ok",
        "data": {
            "articles_count": len(articles),
            "articles": [{"title": a["title"], "url": a["url"]} for a in articles],
            "city": city
        }
    }

@app.get("/")
async def root():
    """Root endpoint with API information."""
    return {
        "message": "API Aggregation System",
        "description": "Aggregates weather and news data for cities",
        "endpoints": {
            "aggregate": "/aggregate/{city}",
            "docs": "/docs",
            "openapi": "/openapi.json"
        }
    }

@app.get("/aggregate/{city}")
async def aggregate(city: str):
    """Aggregate weather and news data for a specific city."""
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

@app.get("/health")
async def health_check():
    """Health check endpoint."""
    return {"status": "healthy"}

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8003, reload=True)
