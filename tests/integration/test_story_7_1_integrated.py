import asyncio
import logging
from memory.engine import MemoryEngine
from agents.manus_agent import ManusAgent
from agents.llm_client import OllamaClient
from memory.schemas import PlaneType

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

async def test_integrated_search_and_extract():
    print("\n🚀 Testing Integrated Story 7.1: Search & Extract Flow")
    
    engine = MemoryEngine(session_id="test_7_1", thread_id="search_extract")
    client = OllamaClient()
    agent = ManusAgent(engine, client)
    
    query = "Find the latest revenue of NVIDIA for FY25 and extract the specific service line breakdown."
    print(f"\nUser: {query}")
    
    result = await agent.chat(query)
    
    response = result.get("response", "")
    metadata = result.get("metadata", {})
    execution_log = metadata.get("execution_log", "")
    
    print(f"\nAssistant: {response[:500]}...")
    print(f"\nExecution Log Summary:\n{execution_log}")
    
    # Assertions
    # 1. Check if web_search was called
    if "web_search" in execution_log:
        print("✅ SUCCESS: web_search tool was invoked.")
    else:
        print("❌ FAILURE: web_search tool was NOT invoked.")
    
    # 2. Check if extract_web_content was called (if model was smart enough to deep dive)
    if "extract_web_content" in execution_log:
        print("✅ SUCCESS: extract_web_content tool was invoked.")
    else:
        print("ℹ️ INFO: extract_web_content was not invoked (LLM might have found enough in snippets).")

    # 3. Check for grounded response
    if "NVIDIA" in response and ("revenue" in response.lower() or "billion" in response.lower()):
        print("✅ SUCCESS: Response contains NVIDIA revenue data.")
    else:
        print("❌ FAILURE: Response lacks grounded data.")

if __name__ == "__main__":
    asyncio.run(test_integrated_search_and_extract())
