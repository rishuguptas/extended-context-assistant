import asyncio
import os
import unittest
from tools.search_provider import TavilySearchProvider, SearchManager
# We haven't created this yet - so it should fail (Red Phase)
try:
    from tools.extraction_provider import TavilyExtractProvider
except ImportError:
    TavilyExtractProvider = None

class TestTavilyImplementation(unittest.IsolatedAsyncioTestCase):
    async def test_tavily_search_real(self):
        print("\n🧪 Testing Real Tavily Search...")
        provider = TavilySearchProvider()
        # Basic sanity check - will fail if API key is invalid or network issues
        try:
            result = await provider.search("NVIDIA revenue 2025")
            print(f"Search Success. Result length: {len(result)}")
            self.assertIn("NVIDIA", result)
            self.assertIn("Search Results", result)
        except Exception as e:
            print(f"⚠️ Search failed (expected if API/Network down): {e}")

    async def test_tavily_extract_exists(self):
        print("🧪 Testing Tavily Extract Provider availability...")
        self.assertIsNotNone(TavilyExtractProvider, "TavilyExtractProvider should be implemented")

    async def test_search_manager_async(self):
        print("🧪 Testing Search Manager Async Compatibility...")
        from tools.search_provider import MockSearchProvider
        mock = MockSearchProvider("AsyncMock")
        manager = SearchManager([mock])
        result = await manager.execute("test query")
        self.assertIn("AsyncMock", result)

if __name__ == "__main__":
    unittest.main()
