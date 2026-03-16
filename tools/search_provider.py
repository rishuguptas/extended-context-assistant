import asyncio
import httpx
import os
import random
from typing import List, Optional, Protocol, Dict, Any

class SearchProvider(Protocol):
    name: str
    async def search(self, query: str, api_key: Optional[str] = None) -> str:
        ...

class TavilySearchProvider:
    def __init__(self, api_key: Optional[str] = None):
        self.name = "Tavily"
        self.api_key = api_key or os.getenv("TAVILY_API_KEY")
        if not self.api_key:
            # Require the key to be passed or configured
            raise ValueError("TAVILY_API_KEY environment variable is not set. Please set it to use TavilySearchProvider.")

    async def search(self, query: str, api_key: Optional[str] = None) -> str:
        url = "https://api.tavily.com/search"
        active_key = api_key or self.api_key
        payload = {
            "api_key": active_key,
            "query": query,
            "search_depth": "basic",
            "max_results": 5
        }
        async with httpx.AsyncClient() as client:
            response = await client.post(url, json=payload, timeout=30.0)
            response.raise_for_status()
            results = response.json().get("results", [])
            
            formatted = f"Search Results for '{query}':\n\n"
            for i, res in enumerate(results):
                formatted += f"{i+1}. {res.get('title')}\nURL: {res.get('url')}\nContent: {res.get('content')}\n\n"
            return formatted

class MockSearchProvider:
    def __init__(self, name: str, fail_rate: float = 0.0):
        self.name = name
        self.fail_rate = fail_rate

    async def search(self, query: str, api_key: Optional[str] = None) -> str:
        await asyncio.sleep(0.1) # Simulate network lag
        if random.random() < self.fail_rate:
            raise Exception(f"{self.name} failed connection.")
        
        q = query.lower()
        if "manali" in q and "homestay" in q:
            return (
                f"[{self.name}] Deep Search Results for Manali Homestays:\n"
                "1. **Johnson Orchards Homestay**: Quaint cottage in Old Manali. ₹4,500/night.\n"
                "2. **The Himalayan Hearth**: Traditional wood-and-stone style. ₹3,200/night.\n"
                "3. **Apple Bud Cottages**: Secluded location near Hadimba Temple. ₹4,800/night."
            )
            
        return f"[{self.name}] Result for '{query}'"

class SearchManager:
    def __init__(self, providers: List[SearchProvider]):
        self.providers = providers

    async def execute(self, query: str, api_key: Optional[str] = None) -> str:
        errors = []
        for provider in self.providers:
            try:
                # In a real system, we'd log this to the agent's internal history
                return await provider.search(query, api_key=api_key)
            except Exception as e:
                errors.append(f"{provider.name}: {str(e)}")
                continue
        
        raise Exception(f"All search providers failed: {', '.join(errors)}")
