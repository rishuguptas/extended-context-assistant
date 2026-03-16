import httpx
import os
import logging
from typing import List, Optional, Dict, Any

logger = logging.getLogger(__name__)

class TavilyExtractProvider:
    def __init__(self, api_key: Optional[str] = None):
        self.name = "TavilyExtract"
        self.api_key = api_key or os.getenv("TAVILY_API_KEY")
        if not self.api_key:
            self.api_key = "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"

    async def extract(self, urls: List[str], api_key: Optional[str] = None) -> List[Dict[str, Any]]:
        """
        Fetches full markdown content for a list of URLs.
        """
        active_key = api_key or self.api_key
        url = "https://api.tavily.com/extract"
        payload = {
            "api_key": active_key,
            "urls": urls
        }
        
        async with httpx.AsyncClient() as client:
            try:
                response = await client.post(url, json=payload, timeout=30.0)
                response.raise_for_status()
                data = response.json()
                results = data.get("results", [])
                
                # Cleanup results - remove huge images/base64 if needed
                return results
            except Exception as e:
                logger.error(f"Tavily Extract Error: {e}")
                return [{"url": u, "content": f"Extraction failed: {str(e)}", "error": True} for u in urls]
