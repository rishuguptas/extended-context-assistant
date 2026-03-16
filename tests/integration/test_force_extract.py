import asyncio
import logging
from memory.engine import MemoryEngine
from agents.manus_agent import ManusAgent
from agents.llm_client import OllamaClient
from memory.schemas import PlaneType

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

async def test_force_extract():
    print("\n🚀 Testing Force Extract Flow")
    
    engine = MemoryEngine(session_id="test_7_1_force", thread_id="force_extract")
    client = OllamaClient()
    agent = ManusAgent(engine, client)
    
    # Very specific URLs to force extraction
    query = "Extract the full markdown content from https://www.nvidia.com/en-us/about-nvidia/ and tell me the mission statement."
    print(f"\nUser: {query}")
    
    result = await agent.chat(query)
    
    response = result.get("response", "")
    metadata = result.get("metadata", {})
    execution_log = metadata.get("execution_log", "")
    
    print(f"\nAssistant: {response[:500]}...")
    print(f"\nExecution Log Summary:\n{execution_log}")
    
    if "extract_web_content" in execution_log:
        print("✅ SUCCESS: extract_web_content tool was invoked.")
    else:
        print("❌ FAILURE: extract_web_content tool was NOT invoked.")

if __name__ == "__main__":
    asyncio.run(test_force_extract())
