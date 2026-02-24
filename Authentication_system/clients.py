# clients.py
import httpx
from typing import Optional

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