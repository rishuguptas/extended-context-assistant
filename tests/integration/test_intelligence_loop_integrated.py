import asyncio
import logging
import json
from memory.engine import MemoryEngine
from agents.manus_agent import ManusAgent
from agents.llm_client import OllamaClient
from memory.schemas import PlaneType

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

async def test_intelligence_loop_flow():
    print("\n🚀 Testing Integrated Story 7.3: Intelligence Loop (D-E-R)")
    
    # Use a fresh session for clean verification
    engine = MemoryEngine(session_id="test_7_3", thread_id="intelligence_loop")
    client = OllamaClient()
    
    if not await client.health_check():
        print("❌ SKIPPING: Ollama not running")
        return

    agent = ManusAgent(engine, client)
    
    # Step 1: Force an extraction and verify distillation
    # We'll use a specific URL that we know has facts
    url = "https://nvidianews.nvidia.com/news/nvidia-announces-financial-results-for-third-quarter-fiscal-2025"
    query = "What was NVIDIA's revenue in Q3 FY2025 and what did Jensen say about Blackwell?"
    
    print(f"\nUser: {query}")
    
    # We call the tool directly via engine to verify the loop
    print("\nExecuting extraction tool directly to verify distillation...")
    results = await engine.tools.execute_tool("extract_web_content", {"urls": [url], "query": "NVIDIA Q3 FY2025 revenue and Blackwell"})
    
    # 1. Verify Structure of results (Stage D)
    print(f"Tool Result Status: {results.get('status')}")
    if results.get("status") != "success":
        print(f"Tool Error: {results.get('message')}")
    assert results["status"] == "success"
    processed = results["results"][0]
    assert "distilled_facts" in processed
    facts = processed["distilled_facts"]
    print(f"✅ Stage D Success: Extracted {len(facts)} facts.")
    for f in facts:
        print(f"  - {f}")

    # 2. Verify Belief Plane Promotion (Stage S)
    print("\nRunning agent chat to verify Stage S promotion...")
    chat_result = await agent.chat(query)
    
    response = chat_result.get("response", "")
    print(f"\nAssistant: {response[:500]}...")
    
    # Check Belief Plane
    beliefs = engine.manager.get_entries(PlaneType.BELIEF)
    print(f"\nBelief Plane Size: {len(beliefs)}")
    for b in beliefs:
        print(f"  - [{b.verification_status}] {b.content}")
    
    stored_facts = [b.content.lower() for b in beliefs]
    has_revenue = any("35.1" in f or "revenue" in f for f in stored_facts)
    has_blackwell = any("blackwell" in f for f in stored_facts)
    
    if has_revenue:
        print("✅ SUCCESS: Revenue fact promoted to Belief Plane.")
    else:
        print("❌ FAILURE: Revenue fact NOT found in Belief Plane.")
        
    if has_blackwell:
        print("✅ SUCCESS: Blackwell fact promoted to Belief Plane.")
    else:
        print("❌ FAILURE: Blackwell fact NOT found in Belief Plane.")

if __name__ == "__main__":
    asyncio.run(test_intelligence_loop_flow())
